"""Tests that varserver_client.py publishes only values the PVS returned.

A value that was missing from a response used to be filled in with 0. For the
gateway that meant a fake reboot (uptime 0) or 0% flash usage; for a lifetime
energy counter it would be recorded as the counter falling to zero and coming
back. A missing key is now left out, so the sensor holds its last value.
"""
from unittest.mock import AsyncMock

import pytest

from custom_components.sunpower.data_processor import convert_sunpower_data
from custom_components.sunpower.varserver_client import VarserverClient

GATEWAY = {
    "/sys/info/model": "PVS6",
    "/sys/info/hwrev": "6.02",
    "/sys/info/sw_rev": "2025.10.20.61846",
    "/sys/info/uptime": "48311",
    "/sys/info/ram_usage": "6",
    "/sys/info/flash_usage": "73",
    "/sys/info/cpu_usage": "12",
    "/sys/pvs/flashwear_type_b": "0x09",
}

INVERTER = {
    "sn": "E00100000000001", "prodMdlNm": "AC_Module_Type_E",
    "msmtEps": "2026-11-30T00:40:00Z", "p3phsumKw": "0.21", "vln3phavgV": "241.5",
    "i3phsumA": "0.87", "freqHz": "60.0", "tHtsnkDegc": "31.0",
    "ltea3phsumKwh": "4321.987",
}

METER = {
    "sn": "PVS6M00000001p", "prodMdlNm": "PVS6M0400p",
    "msmtEps": "2026-11-30T00:40:00Z", "p3phsumKw": "1.9", "v12V": "243.0",
    "freqHz": "60.0", "netLtea3phsumKwh": "20123.456", "ctSclFctr": "50",
}


def make_client(gateway_vars):
    client = VarserverClient(session=None, host="192.168.1.50", password="ABCDE")
    client._request_var = AsyncMock(side_effect=lambda name: gateway_vars.get(name))
    return client


def without(source, key):
    return {k: v for k, v in source.items() if k != key}


# --- gateway ----------------------------------------------------------------

async def test_gateway_values_unchanged_when_all_returned():
    gateway = await make_client(GATEWAY)._build_gateway("ZT000000000000000")
    assert gateway["dl_uptime"] == "48311"
    assert gateway["dl_cpu_load"] == "0.12"
    assert gateway["ram_usage_percent"] == "6"
    assert gateway["flash_usage_percent"] == "73"
    assert gateway["flashwear_percent"] == "90"


@pytest.mark.parametrize("var_name,key", [
    ("/sys/info/uptime", "dl_uptime"),
    ("/sys/info/cpu_usage", "dl_cpu_load"),
    ("/sys/info/ram_usage", "ram_usage_percent"),
    ("/sys/info/flash_usage", "flash_usage_percent"),
])
async def test_missing_gateway_var_is_left_out(var_name, key):
    """One request timing out must not publish a 0 for that value."""
    gateway = await make_client(without(GATEWAY, var_name))._build_gateway("ZT000000000000000")
    assert key not in gateway
    others = {"dl_uptime", "dl_cpu_load", "ram_usage_percent", "flash_usage_percent"} - {key}
    assert others <= gateway.keys()


@pytest.mark.parametrize("bad", ["", "n/a", None])
async def test_unreadable_gateway_var_is_left_out(bad):
    gateway = await make_client(GATEWAY | {"/sys/info/flash_usage": bad})._build_gateway("ZT000000000000000")
    assert "flash_usage_percent" not in gateway
    assert gateway["dl_uptime"] == "48311"


async def test_genuine_zero_gateway_value_is_kept():
    gateway = await make_client(GATEWAY | {"/sys/info/cpu_usage": "0"})._build_gateway("ZT000000000000000")
    assert gateway["dl_cpu_load"] == "0.0"


# --- lifetime counters ------------------------------------------------------

async def build(method, raw):
    client = make_client(GATEWAY)
    client._group_devices = AsyncMock(return_value=[raw])
    return (await getattr(client, method)())[0]


async def test_inverter_lifetime_published_when_returned():
    inverter = await build("_build_inverters", INVERTER)
    assert inverter["ltea_3phsum_kwh"] == "4321.99"


async def test_inverter_without_lifetime_omits_it_and_keeps_the_rest():
    inverter = await build("_build_inverters", without(INVERTER, "ltea3phsumKwh"))
    assert "ltea_3phsum_kwh" not in inverter
    assert inverter["p_3phsum_kw"] == "0.21"


async def test_inverter_genuine_zero_lifetime_is_kept():
    """A newly installed inverter really is at 0 kWh."""
    inverter = await build("_build_inverters", INVERTER | {"ltea3phsumKwh": "0"})
    assert inverter["ltea_3phsum_kwh"] == "0.0"


async def test_meter_lifetime_published_when_returned():
    meter = await build("_build_meters", METER)
    assert meter["net_ltea_3phsum_kwh"] == "20123.46"


async def test_meter_without_lifetime_omits_it_and_keeps_the_rest():
    meter = await build("_build_meters", without(METER, "netLtea3phsumKwh"))
    assert "net_ltea_3phsum_kwh" not in meter
    assert meter["p_3phsum_kw"] == "1.9"


# --- virtual production meter -----------------------------------------------

def converted(inverters):
    pvs = {"DEVICE_TYPE": "PVS", "SERIAL": "ZT000000000000000", "MODEL": "PVS6"}
    data = convert_sunpower_data({"devices": [pvs, *inverters]})
    return data["Power Meter"]["ZT000000000000000pv"]


def legacy_inverter(serial, lifetime):
    device = {"DEVICE_TYPE": "Inverter", "SERIAL": serial, "STATE": "working",
              "p_mppt1_kw": "0.2", "i_3phsum_a": "0.8"}
    if lifetime is not None:
        device["ltea_3phsum_kwh"] = lifetime
    return device


def test_virtual_meter_sums_lifetime_when_every_inverter_has_one():
    vmeter = converted([legacy_inverter("E1", "100.5"), legacy_inverter("E2", "200.25")])
    assert vmeter["net_ltea_3phsum_kwh"] == 300.75


def test_virtual_meter_omits_lifetime_when_an_inverter_has_none():
    """A sum without one inverter would be short by its whole production."""
    vmeter = converted([legacy_inverter("E1", "100.5"), legacy_inverter("E2", None)])
    assert "net_ltea_3phsum_kwh" not in vmeter
    assert vmeter["p_3phsum_kw"] == pytest.approx(0.4)
