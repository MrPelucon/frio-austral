from datetime import datetime, timedelta, timezone
import pytest
from friotrack.live_simulation import demo_vehicle, demo_sensor, sample, vehicle_profile, simulated_position
from friotrack.thermal_rules import evaluate_samples


def test_only_known_demo_identifiers():
    assert demo_vehicle("CAM-08", "FA-0008")
    assert demo_vehicle("SIM-1234ABCD", "S1234ABCD")
    assert not demo_vehicle("CAM-08", "REAL-01")
    assert not demo_vehicle("CAM-36", "FA-0036")
    assert demo_sensor("S-DEMO-08")
    assert demo_sensor("SIM-1234ABCD")
    assert not demo_sensor("REAL-SENSOR")


@pytest.mark.parametrize("code,profile", [("CAM-01","NORMAL"),("CAM-05","DESVIACION"),
    ("CAM-08","CRITICA"),("CAM-11","RIESGO"),("CAM-07","DESCONEXION")])
def test_independent_profiles(code, profile):
    assert vehicle_profile(code) == profile


def test_normal_sensor_changes_without_exiting_range():
    values = [sample("CAM-01", "S-DEMO-01", t)[1] for t in range(0,300,15)]
    assert len(set(values)) > 1
    assert all(-22 <= x <= -18 for x in values)


def test_dropout_then_recovery():
    assert sample("CAM-07","S-DEMO-07",0) == ("SIN_SEÑAL", None)
    phase, value = sample("CAM-07","S-DEMO-07",720)
    assert phase == "RECUPERACION" and -22 <= value <= -18


@pytest.mark.parametrize("truck,sensor,expected", [
    ("CAM-08","S-DEMO-08","ALERTA_CRITICA"),("CAM-11","S-DEMO-11","CADENA_ROTA")])
def test_real_time_thresholds_and_recovery(truck,sensor,expected):
    start = datetime(2026,12,8,tzinfo=timezone.utc)
    rows = [(start+timedelta(seconds=t), sample(truck,sensor,t)[1]) for t in range(0,916,15)]
    assert evaluate_samples(rows[:-1])[0] == "PRECAUCION"
    assert evaluate_samples(rows)[0] == expected
    rows.append((start+timedelta(seconds=1500),sample(truck,sensor,1500)[1]))
    assert evaluate_samples(rows)[0] == "NORMAL"


def test_positions_bounded_and_changing():
    first = simulated_position(-42,-73,"CAM-01",0)
    second = simulated_position(-42,-73,"CAM-01",15)
    assert first != second
    assert all(abs(a-b) <= .00201 for a,b in zip(first,(-42,-73)))
    assert simulated_position(None,-73,"CAM-01",0) is None


@pytest.mark.parametrize("truck,sensor,expected", [
    ("CAM-08","S-DEMO-08","ALERTA_CRITICA"),("CAM-11","S-DEMO-11","CADENA_ROTA")])
def test_five_minute_cadence_confirms_before_recovery(truck,sensor,expected):
    start = datetime(2026,12,8,tzinfo=timezone.utc)
    rows = [(start+timedelta(seconds=t),sample(truck,sensor,t)[1]) for t in range(0,1201,300)]
    assert evaluate_samples(rows[:4])[0] == "PRECAUCION"
    assert evaluate_samples(rows)[0] == expected
    rows.append((start+timedelta(seconds=1500),sample(truck,sensor,1500)[1]))
    assert evaluate_samples(rows)[0] == "NORMAL"
