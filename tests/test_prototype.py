import os
import sqlite3
from datetime import datetime, timedelta, timezone
import pytest
from friotrack.security import CryptoBox, TokenSigner, Forbidden, require_https, strict_tls_context, validate_temperature
from friotrack.storage import LocalStore, CloudStore, LOCAL_SCHEMA
from friotrack.thermal import ThermalMonitor
from friotrack.server import IngestService
from friotrack.sync import SyncManager, SimulatedTransport

T0 = datetime(2026, 11, 17, tzinfo=timezone.utc)


@pytest.fixture
def env():
    cipher=CryptoBox(os.urandom(32))
    signer=TokenSigner(os.urandom(32))
    local=LocalStore(":memory:",cipher)
    cloud=CloudStore(":memory:")
    server=IngestService(cloud, signer)
    transport=SimulatedTransport(server, online=False)
    token=signer.mint('c1','conductor',['r1'])
    return local,cloud,server,transport,token,signer,cipher


def ingest(local, value, mins, route='r1', driver='c1'):
    return local.add_reading(route,driver,'cam1',T0+timedelta(minutes=mins),value,-41.5,-72.9)


def test_persists_offline_then_syncs_ack(env):
    l,c,server,t,token,_,_ = env
    ingest(l,-20,0); ingest(l,-19,5)
    manager=SyncManager(l,t,token)
    assert manager.sync_once()=={'alerts':0,'readings':0,'pending':2}
    assert c.count('received_readings')==0
    t.online=True
    assert manager.sync_once()['readings']==2
    assert manager.sync_once()['readings']==0
    assert c.count('received_readings')==2
    assert all(row['status']=='SINCRONIZADO' for row in l.for_route('r1'))


def test_warning_strict_more_than_15_minutes(env):
    l,*_=env
    m=ThermalMonitor(l)
    for min_ in (0,5,10,15):
        ingest(l,-14,min_)
        assert m.evaluate('r1')['events']==[]
    ingest(l,-14,20)
    state=m.evaluate('r1')
    assert len(state['events'])==1
    assert state['events'][0]['type']=='ALERTA_CRITICA'
    assert m.evaluate('r1')['events']==[]
    assert m.evaluate('r1')['state']=='ALERTA_CRITICA'


def test_cooling_resets_continuity(env):
    l,*_=env
    m=ThermalMonitor(l)
    for mins,value in [(0,-14),(5,-14),(10,-20),(15,-14),(20,-14),(25,-14),(30,-14)]:
        ingest(l,value,mins)
    assert not m.evaluate('r1')['events']
    ingest(l,-14,35)
    assert len(m.evaluate('r1')['events'])==1


def test_time_gap_breaks_streak(env):
    l,*_=env
    m=ThermalMonitor(l)
    for mins in (0,5,30,35,40): ingest(l,-14,mins)
    assert m.evaluate('r1')['events']==[]


def test_rupture_after_20min_above_minus12(env):
    l,*_=env
    m=ThermalMonitor(l)
    for mins in (0,5,10,15,20): ingest(l,-11,mins)
    state=m.evaluate('r1')
    assert {'ALERTA_CRITICA','RUPTURA_CADENA'}=={x['type'] for x in state['events']}


def test_email_alert_queued_when_offline_prioritized(env):
    l,c,server,t,token,_,_=env
    m=ThermalMonitor(l)
    for mins in (0,5,10,15,20):
        ingest(l,-14,mins)
        m.evaluate('r1')
    manager=SyncManager(l,t,token)
    assert manager.sync_once()['pending']==6
    t.online=True
    assert manager.sync_once()['alerts']==1
    assert c.count('simulated_email')==1
    assert manager.sync_once()['alerts']==0


def test_rbac_blocks_other_route_and_manager(env):
    l,c,server,t,token,signer,_=env
    ingest(l,-20,0,route='r2')
    row=dict(l.for_route('r2')[0])
    with pytest.raises(Forbidden): server.ingest_reading(row,token)
    manager_token=signer.mint('jefe','gerente',['r2'])
    with pytest.raises(Forbidden): server.ingest_reading(row,manager_token)
    assert c.count('received_readings')==0
    ingest(l,-20,5,route='r1')
    server.ingest_reading(dict(l.for_route('r1')[0]), token)
    with pytest.raises(Forbidden): server.list_dashboard(token, route_id='r2')
    assert len(server.list_dashboard(token, route_id='r1'))==1
    assert len(server.list_dashboard(manager_token))==1


def test_token_tamper_rejected(env):
    _,_,_,_,token,signer,_=env
    body,sig=token.split('.')
    with pytest.raises(Forbidden): signer.verify(body+'.'+('A' if sig[-1]!='A' else 'B'))


def test_sql_injection_is_data(env):
    l,c,server,t,token,signer,_=env
    injected="r1'; DROP TABLE received_readings;--"
    # malicioso jamás se trata como sentencia SQL; tampoco tiene autorización para esa ruta
    ingest(l,-20,0,route=injected)
    with pytest.raises(Forbidden): server.ingest_reading(dict(l.for_route(injected)[0]),token)
    assert c.count('received_readings')==0
    # Un valor hostil en una ruta autorizada queda guardado como dato literal
    allowed=signer.mint('c1','conductor',[injected])
    server.ingest_reading(dict(l.for_route(injected)[0]),allowed)
    assert c.count('received_readings')==1


def test_encryption_and_integrity(env):
    l,*rest=env
    cipher=rest[-1]
    ingest(l,-20,0)
    encrypted=l.for_route('r1')[0]['gps_encrypted']
    assert '-41.500000' not in encrypted
    assert cipher.decrypt(encrypted)=='-41.500000,-72.900000'
    corrupted=encrypted[:-3]+('A' if encrypted[-3]!='A' else 'B')+encrypted[-2:]
    with pytest.raises(Exception): cipher.decrypt(corrupted)


def test_tls_enforced():
    with pytest.raises(ValueError): require_https('http://ejemplo.cl')
    assert require_https('https://cloud.example.invalid')
    import ssl
    assert strict_tls_context().minimum_version==ssl.TLSVersion.TLSv1_3


def test_nonfinite_rejected():
    for x in (float('nan'),float('inf'),True,-120):
        with pytest.raises(ValueError): validate_temperature(x)


def test_ack_idempotent_after_lost_confirmation(env):
    l,c,server,t,token,_,_=env
    ingest(l,-20,0)
    row=dict(l.for_route('r1')[0])
    server.ingest_reading(row,token)
    server.ingest_reading(row,token)
    assert c.count('received_readings')==1


def test_no_mark_pending_on_rejected_authorization(env):
    l,c,s,t,token,signer,_=env
    ingest(l,-20,0)
    t.online=True
    wrong=signer.mint('other','conductor',['r1'])
    with pytest.raises(Forbidden): SyncManager(l,t,wrong).sync_once()
    assert len(l.pending_readings())==1


def test_certificate_generates_full_thermal_chart_and_stream():
    from io import BytesIO
    from friotrack.certificate import render_certificate
    stream = BytesIO()
    dataset = [
        {'id': str(i), 'timestamp_utc': (T0 + timedelta(minutes=5*i)).isoformat(),
         'temperature_c': -20.0 + (i % 7)}
        for i in range(75)
    ]
    digest = render_certificate(stream, dataset, 'RUTA-DEMO')
    assert len(digest) == 64
    assert stream.getvalue().startswith(b'%PDF-')
    assert len(stream.getvalue()) > 2000


def test_certificate_rejects_missing_readings():
    from io import BytesIO
    from friotrack.certificate import render_certificate
    with pytest.raises(ValueError):
        render_certificate(BytesIO(), [], 'RUTA-DEMO')



def test_offline_samples_from_different_sensors_do_not_form_a_streak(env):
    local, *_ = env
    monitor = ThermalMonitor(local)
    for i in range(5):
        local.add_reading('r1','c1','cam1',T0+timedelta(minutes=5*i),-14,-41,-72,
                          sensor_code=('A','B','C')[i % 3])
    assert monitor.evaluate('r1')['state'] == 'PRECAUCION'
    assert not local.pending_alerts()

def test_upgrade_preserves_pending_uuid_and_unattributed_sensor(tmp_path):
    path = tmp_path / 'old.sqlite'
    db = sqlite3.connect(path)
    db.executescript(LOCAL_SCHEMA.replace('sensor_code TEXT, ', ''))
    uid = 'existing'
    db.execute("INSERT INTO readings (id,route_id,driver_id,truck_id,timestamp_utc,temperature_c,gps_encrypted) VALUES(?,?,?,?,?,?,?)",
               (uid,'r','d','t',T0.isoformat(),-20,'stored'))
    db.commit()
    db.close()
    upgraded = LocalStore(path,CryptoBox(os.urandom(32)))
    try:
        reading, = upgraded.pending_readings()
        assert reading['id'] == uid and reading['sensor_code'] is None
        assert reading['gps_encrypted'] == 'stored'
    finally:
        upgraded.db.close()
