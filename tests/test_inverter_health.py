"""Tests for dead-inverter detection in health_check.py.

Before this fix check_inverter_health counted an inverter as working whenever
it had a DATATIME. Inverters missing from a poll are restored from the cache
with their last DATATIME intact, so a dead inverter always had one, and the
24-hour "PERSISTENT INVERTER ISSUE" notification could never fire.
"""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from custom_components.sunpower import _sanitize_cached_inverter
from custom_components.sunpower import health_check
from custom_components.sunpower.health_check import (
    check_inverter_health,
    find_lagging_inverters,
)

SUNSET = datetime(2026, 11, 30, 0, 40, tzinfo=timezone.utc)
HOUR = 3600


def dt(when):
    return when.strftime("%Y,%m,%d,%H,%M,%S")


def fleet(*times):
    """Inverter data keyed E1, E2, ... with the given report times."""
    return {
        f"E{i}": {"SERIAL": f"E{i}", "STATE": "working",
                  "DATATIME": dt(t) if isinstance(t, datetime) else t,
                  "p_3phsum_kw": "0.2"}
        for i, t in enumerate(times, start=1)
    }


# --- find_lagging_inverters -------------------------------------------------

def test_inverters_reporting_together_are_not_lagging():
    assert find_lagging_inverters(fleet(SUNSET, SUNSET, SUNSET)) == set()


def test_sunset_spread_is_tolerated():
    """Observed on a PVS6: siblings stopped 15 minutes apart at sunset."""
    data = fleet(SUNSET, SUNSET, SUNSET - timedelta(minutes=15))
    assert find_lagging_inverters(data) == set()


def test_inverter_behind_its_siblings_is_lagging():
    data = fleet(SUNSET, SUNSET, SUNSET - timedelta(hours=2))
    assert find_lagging_inverters(data) == {"E3"}


def test_frozen_pvs_flags_nothing():
    """All inverters equally old is a PVS problem, not a dead inverter."""
    old = SUNSET - timedelta(days=2)
    assert find_lagging_inverters(fleet(old, old, old)) == set()


def test_single_inverter_cannot_be_judged():
    assert find_lagging_inverters(fleet(SUNSET - timedelta(days=3))) == set()


@pytest.mark.parametrize("bad", [None, "", "garbage", "1970,01,01,00,00,00"])
def test_unusable_timestamp_is_never_judged(bad):
    data = fleet(SUNSET, SUNSET, bad)
    assert find_lagging_inverters(data) == set()


# --- check_inverter_health --------------------------------------------------

@pytest.fixture
def clock(monkeypatch):
    now = {"t": SUNSET.timestamp()}
    monkeypatch.setattr(health_check.time, "time", lambda: now["t"])
    return now


@pytest.fixture
def notified(monkeypatch):
    calls = []
    monkeypatch.setattr(
        "custom_components.sunpower.notifications.notify_batched_inverter_issues",
        lambda hass, entry, cache, errors, recoveries: calls.append((errors, recoveries)),
    )
    return calls


def last_daylight_report(t):
    """Latest report a healthy inverter has made by time t, with daylight
    15:00-00:40 UTC (07:00-16:40 Pacific in late November)."""
    sunrise = t.replace(hour=15, minute=0, second=0)
    if t >= sunrise:
        return t
    sunset = t.replace(hour=0, minute=40, second=0)
    return t if t <= sunset else sunset


def run(cache, data, clock, at):
    clock["t"] = at.timestamp()
    check_inverter_health(None, None, cache, data)


def test_dead_inverter_restored_from_cache_is_reported_after_24h(clock, notified):
    """E3 dies at 14:00. The PVS stops listing it, so each poll restores it
    from the cache (power zeroed, DATATIME kept). Its siblings keep reporting."""
    cache = SimpleNamespace()
    died = datetime(2026, 11, 29, 22, 0, tzinfo=timezone.utc)
    dead = _sanitize_cached_inverter(fleet(died)["E1"] | {"SERIAL": "E3"})

    t = died
    while t < died + timedelta(hours=40):
        data = fleet(last_daylight_report(t), last_daylight_report(t))
        data["E3"] = dead
        run(cache, data, clock, t)
        t += timedelta(minutes=5)

    errors = [e for e, _ in notified if e]
    assert len(errors) == 1
    assert [e["serial"] for e in errors[0]] == ["E3"]
    assert cache.inverter_health["E1"]["was_working"]
    assert not cache.inverter_health["E3"]["was_working"]


def test_frozen_pvs_never_raises_inverter_alert(clock, notified):
    cache = SimpleNamespace()
    data = fleet(SUNSET, SUNSET, SUNSET)
    for hours in range(0, 49):
        run(cache, data, clock, SUNSET + timedelta(hours=hours))
    assert notified == []
    assert all(h["was_working"] for h in cache.inverter_health.values())


def test_late_riser_at_dawn_recovers_without_alert(clock, notified, caplog):
    """E3 wakes 10 minutes after its siblings: flagged briefly, then fine."""
    cache = SimpleNamespace()
    run(cache, fleet(SUNSET, SUNSET, SUNSET), clock, SUNSET + timedelta(hours=1))
    dawn = SUNSET + timedelta(hours=14)
    run(cache, fleet(dawn, dawn, SUNSET), clock, dawn)
    assert not cache.inverter_health["E3"]["was_working"]
    later = dawn + timedelta(minutes=10)
    with caplog.at_level("INFO", logger=health_check.__name__):
        run(cache, fleet(later, later, later), clock, later)
    assert cache.inverter_health["E3"]["was_working"]
    assert notified == []
    assert "recovered" not in caplog.text  # routine, kept at debug


def test_recovery_after_alert_is_reported(clock, notified):
    cache = SimpleNamespace()
    stuck = SUNSET - timedelta(hours=5)
    t = SUNSET
    for _ in range(26):
        run(cache, fleet(t, t, stuck), clock, t)
        t += timedelta(hours=1)
    run(cache, fleet(t, t, t), clock, t)
    recoveries = [r for _, r in notified if r]
    assert [r["serial"] for r in recoveries[0]] == ["E3"]
