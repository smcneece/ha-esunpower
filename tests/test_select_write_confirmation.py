"""Tests that battery select writes report an unconfirmed write.

Regression tests for GitHub issue #112: during a PVS varserver hang a write
times out, set_var() returns False, but the select used to log "set
successfully" and return normally, so automations treated the change as sent.
"""
import logging
from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.sunpower.battery_handler import fetch_battery_config
from custom_components.sunpower.select import (
    SunPowerBatteryModeSelect,
    SunPowerReservePercentageSelect,
)


def make(select_cls, set_var_result):
    coordinator = MagicMock()
    coordinator.async_request_refresh = AsyncMock()
    coordinator.data = {"battery_config": {"control_mode": "SELF_CONSUMPTION",
                                           "min_customer_soc": "0.20"}}
    client = MagicMock()
    client.set_var = AsyncMock(return_value=set_var_result)
    client.get_var = AsyncMock(return_value=None)
    return select_cls(coordinator, MagicMock(), "ZT000000000000F0000", client)


CASES = [
    (SunPowerBatteryModeSelect, "Reserve"),
    (SunPowerReservePercentageSelect, "40%"),
]


@pytest.mark.parametrize("select_cls,option", CASES)
async def test_unconfirmed_write_raises(select_cls, option, caplog):
    select = make(select_cls, set_var_result=False)
    with caplog.at_level(logging.INFO):
        with pytest.raises(HomeAssistantError, match="did not confirm"):
            await select.async_select_option(option)
    # A refresh is answered from the cache, or stalls the error during a hang.
    select.coordinator.async_request_refresh.assert_not_awaited()
    select._client.get_var.assert_awaited_once()
    assert "successfully" not in caplog.text
    assert "did not confirm" in caplog.text


@pytest.mark.parametrize("select_cls,option", CASES)
async def test_confirmed_write_succeeds(select_cls, option, caplog):
    select = make(select_cls, set_var_result=True)
    with caplog.at_level(logging.INFO):
        await select.async_select_option(option)
    select._client.set_var.assert_awaited_once()
    select.coordinator.async_request_refresh.assert_awaited_once()
    assert "successfully" in caplog.text


@pytest.mark.parametrize("select_cls,option", CASES)
async def test_exception_from_client_still_propagates(select_cls, option):
    select = make(select_cls, set_var_result=True)
    select._client.set_var.side_effect = RuntimeError("boom")
    with pytest.raises(RuntimeError):
        await select.async_select_option(option)
    select.coordinator.async_request_refresh.assert_not_awaited()


@pytest.mark.parametrize("select_cls,option,value", [
    (SunPowerBatteryModeSelect, "Reserve", "BACKUP_ONLY"),
    (SunPowerReservePercentageSelect, "40%", "0.40"),
])
async def test_unconfirmed_write_that_landed_is_shown(select_cls, option, value):
    """The write took effect despite the timeout: show the PVS's real value."""
    select = make(select_cls, set_var_result=False)
    select._client.get_var.return_value = value
    remembered = select.coordinator.data["battery_config"]
    with pytest.raises(HomeAssistantError):
        await select.async_select_option(option)
    assert select.current_option == option
    # Updated in place, so the coordinator's last known config has it too.
    assert select.coordinator.data["battery_config"] is remembered
    select.coordinator.async_update_listeners.assert_called_once()


@pytest.mark.parametrize("select_cls,option", CASES)
async def test_failed_reread_still_reports_the_write(select_cls, option):
    select = make(select_cls, set_var_result=False)
    before = select.current_option
    select._client.get_var.side_effect = RuntimeError("boom")
    with pytest.raises(HomeAssistantError, match="did not confirm"):
        await select.async_select_option(option)
    assert select.current_option == before


@pytest.mark.parametrize("mode,soc,expected", [
    ("BACKUP_ONLY", "0.40", {"control_mode": "BACKUP_ONLY", "min_customer_soc": "0.40"}),
    (None, "0.40", {"min_customer_soc": "0.40"}),
    (None, None, {}),
])
async def test_fetch_battery_config_omits_missing_values(mode, soc, expected):
    client = MagicMock()
    client.get_var = AsyncMock(side_effect=[mode, soc])
    assert await fetch_battery_config(client) == expected
