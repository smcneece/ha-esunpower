"""Tests that sensor units in const.py match the unit named in each PVS field.

PVS field names end in their unit (p_3phsum_kw, q_3phsum_kvar, s_3phsum_kva).
The reactive and apparent power sensors were labelled var and VA while passing
the kvar/kVA values through unchanged, so they read 1000x too small.
"""
import json
import math
from pathlib import Path

import pytest
from homeassistant.const import (
    UnitOfApparentPower,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfReactivePower,
    UnitOfTemperature,
)

from custom_components.sunpower.const import SUNPOWER_SENSORS

SAMPLE_DATA_PATH = Path(__file__).parent.parent / "json-data" / "dl_cgi.json"

# Longest suffix first, so "_kva" is not read as "_a" and "_kwh" not as "_kw".
SUFFIX_UNITS = [
    ("_kvar", UnitOfReactivePower.KILO_VOLT_AMPERE_REACTIVE),
    ("_degc", UnitOfTemperature.CELSIUS),
    ("_kwh", UnitOfEnergy.KILO_WATT_HOUR),
    ("_kva", UnitOfApparentPower.KILO_VOLT_AMPERE),
    ("_kw", UnitOfPower.KILO_WATT),
    ("_hz", UnitOfFrequency.HERTZ),
    ("_a", UnitOfElectricCurrent.AMPERE),
    ("_v", UnitOfElectricPotential.VOLT),
]


def suffixed_sensors():
    for device in SUNPOWER_SENSORS.values():
        for key, sensor in device["sensors"].items():
            for suffix, unit in SUFFIX_UNITS:
                if sensor["field"].endswith(suffix):
                    yield pytest.param(sensor, unit, id=f"{key}:{sensor['field']}")
                    break


@pytest.mark.parametrize("sensor,expected_unit", suffixed_sensors())
def test_unit_matches_field_suffix(sensor, expected_unit):
    assert sensor["unit"] == expected_unit


def test_sample_meter_values_are_kilo_units():
    """In the sample PVS data S = sqrt(P^2 + Q^2) holds with all three in kilo
    units, which shows q_3phsum_kvar and s_3phsum_kva are kvar and kVA."""
    devices = json.loads(SAMPLE_DATA_PATH.read_text())["devices"]
    meters = [d for d in devices if "s_3phsum_kva" in d]
    assert meters
    for meter in meters:
        p = float(meter["p_3phsum_kw"])
        q = float(meter["q_3phsum_kvar"])
        s = float(meter["s_3phsum_kva"])
        assert math.hypot(p, q) == pytest.approx(s, rel=0.05)
