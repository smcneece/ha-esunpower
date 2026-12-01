"""Tests for frozen-meter detection in varserver_client.py.

Observed on a live PVS6 (firmware 2025.10.20.61846): from 01:50 local time both
the production and consumption meters kept the same msmtEps and the same
values for more than four hours. Every /vars poll still returned HTTP 200, the
gateway's uptime kept advancing, and the meter State binary sensor stayed on,
because the varserver client always reported STATE "working". An integration
reload and two Home Assistant restarts did not clear it.
"""
import logging
from unittest.mock import AsyncMock

import pytest

from custom_components.sunpower import varserver_client
from custom_components.sunpower.const import METER_DEVICE_TYPE, SUNPOWER_SENSORS
from custom_components.sunpower.varserver_client import (
    METER_STALE_AFTER_SECONDS,
    VarserverClient,
)

T0 = "2026-11-30T09:50:00Z"
T1 = "2026-11-30T09:55:00Z"


@pytest.fixture
def clock(monkeypatch):
    """Controllable monotonic clock for the client module."""
    now = [1000.0]
    monkeypatch.setattr(varserver_client.time, "monotonic", lambda: now[0])
    return now


def make_client():
    return VarserverClient(session=None, host="192.168.1.50", password="ABCDE")


def test_new_timestamps_are_working(clock):
    client = make_client()
    assert client._meter_state("M1", T0) == ("working", "Working")
    clock[0] += 300
    assert client._meter_state("M1", T1) == ("working", "Working")


def test_unchanged_within_threshold_is_working(clock):
    """Several polls inside one 5-minute measurement interval are normal."""
    client = make_client()
    client._meter_state("M1", T0)
    clock[0] += METER_STALE_AFTER_SECONDS - 1
    assert client._meter_state("M1", T0)[0] == "working"


def test_unchanged_past_threshold_is_stale_and_warns_once(clock, caplog):
    client = make_client()
    client._meter_state("M1", T0)
    clock[0] += METER_STALE_AFTER_SECONDS
    with caplog.at_level(logging.WARNING):
        state, descr = client._meter_state("M1", T0)
        clock[0] += 300
        client._meter_state("M1", T0)
    assert state == "error"
    assert T0 in descr
    assert caplog.text.count("frozen on the PVS side") == 1


def test_new_reading_recovers(clock, caplog):
    client = make_client()
    client._meter_state("M1", T0)
    clock[0] += METER_STALE_AFTER_SECONDS
    assert client._meter_state("M1", T0)[0] == "error"
    clock[0] += 300
    with caplog.at_level(logging.INFO):
        assert client._meter_state("M1", T1) == ("working", "Working")
    assert "reporting new readings again" in caplog.text
    # The stale timer restarts from the new reading.
    clock[0] += METER_STALE_AFTER_SECONDS - 1
    assert client._meter_state("M1", T1)[0] == "working"


def test_missing_timestamp_is_never_judged(clock):
    client = make_client()
    for _ in range(5):
        assert client._meter_state("M1", None)[0] == "working"
        clock[0] += METER_STALE_AFTER_SECONDS


def test_meters_are_tracked_independently(clock):
    client = make_client()
    client._meter_state("P", T0)
    client._meter_state("C", T0)
    clock[0] += METER_STALE_AFTER_SECONDS
    assert client._meter_state("P", T1)[0] == "working"
    assert client._meter_state("C", T0)[0] == "error"


async def test_build_meters_reports_stale_state(clock):
    """End to end through _build_meters with the PVS serving a frozen reading."""
    client = make_client()
    frozen = [{"sn": "PVS6M00000000c", "prodMdlNm": "PVS6M0400c", "msmtEps": T0,
               "netLtea3phsumKwh": "24937.09", "posLtea3phsumKwh": "42193.81",
               "negLtea3phsumKwh": "17256.44"}]
    client._group_devices = AsyncMock(return_value=frozen)

    first = (await client._build_meters())[0]
    clock[0] += METER_STALE_AFTER_SECONDS
    later = (await client._build_meters())[0]

    assert first["STATE"] == "working"
    assert later["STATE"] == "error"
    assert later["DATATIME"] == "2026,11,30,09,50,00"


def test_meter_last_reported_sensor_defined():
    """Meters expose the PVS measurement timestamp, as inverters already do."""
    sensor = SUNPOWER_SENSORS[METER_DEVICE_TYPE]["sensors"]["METER_LAST_REPORTED"]
    assert sensor["field"] == "DATATIME"
    assert sensor["device"] == "timestamp"
