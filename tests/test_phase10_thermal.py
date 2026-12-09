"""Regresiones puras: vigencia, umbrales y recuperación."""
from datetime import datetime, timedelta, timezone
import pytest
from friotrack.thermal_rules import fresh_sample, preventive_warning, recovery_from_latest, route_episodes

NOW = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)


@pytest.mark.parametrize("seconds,expected", [(0,True),(600,True),(601,False),(-1,False)])
def test_freshness(seconds, expected):
    assert fresh_sample(NOW-timedelta(seconds=seconds), NOW) is expected


@pytest.mark.parametrize("value,age,expected", [
    (-15,0,False),(-14.99,0,True),(-11,600,True),(-11,601,False),(-11,-1,False),
])
def test_preventive(value, age, expected):
    assert preventive_warning(value,NOW-timedelta(seconds=age),NOW) is expected


def test_recovery_requires_every_current_sensor_and_recent_samples():
    boundary=NOW-timedelta(minutes=20)
    rows={1:(NOW,-20),2:(NOW-timedelta(minutes=10),-22)}
    assert recovery_from_latest(rows,{1,2},boundary,NOW)==NOW
    assert recovery_from_latest(rows,{1,2,3},boundary,NOW) is None
    assert recovery_from_latest(rows,set(),boundary,NOW) is None
    rows[2]=(NOW-timedelta(minutes=11),-20)
    assert recovery_from_latest(rows,{1,2},boundary,NOW) is None


@pytest.mark.parametrize("stamp,value", [
    (NOW-timedelta(minutes=5),-17),(NOW+timedelta(seconds=1),-20),
    (NOW-timedelta(minutes=20),-20),
])
def test_recovery_rejects_bad_or_future_samples(stamp,value):
    assert recovery_from_latest({1:(stamp,value)},{1},NOW-timedelta(minutes=20),NOW) is None


def test_late_sample_fills_gap_without_inventing_time():
    start=NOW-timedelta(minutes=30)
    rows=[(start+timedelta(minutes=m),-14) for m in (0,5,20,25)]
    rows.append((NOW,-20))
    assert route_episodes({1:rows})==[]
    rows.append((start+timedelta(minutes=10),-14))
    episodes=route_episodes({1:rows})
    assert len(episodes)==1
    events,recovered=episodes[0]
    assert events==[("ALERTA_CRITICA",start,start+timedelta(minutes=20),1)]
    assert recovered==NOW
