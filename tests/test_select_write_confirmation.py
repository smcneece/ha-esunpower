"""Tests that battery select writes report an unconfirmed write.

Regression tests for GitHub issue #112: during a PVS varserver hang a write
times out, set_var() returns False, but the select used to log "set
successfully" and return normally, so automations treated the change as sent.
"""
import logging
from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.exceptions import HomeAssistantError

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
    return select_cls(coordinator, MagicMock(), "ZT000000000000F0000", client)


CASES = [
    (SunPowerBatteryModeSelect, "Reserve"),
    (SunPowerReservePercentageSelect, "40%"),
]


@pytest.mark.parametrize("select_cls,option", CASES)
async def test_unconfirmed_write_raises_and_refreshes(select_cls, option, caplog):
    select = make(select_cls, set_var_result=False)
    with caplog.at_level(logging.INFO):
        with pytest.raises(HomeAssistantError, match="did not confirm"):
            await select.async_select_option(option)
    # The change can still take effect, so the real value is re-read.
    select.coordinator.async_request_refresh.assert_awaited_once()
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
