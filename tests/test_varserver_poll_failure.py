"""Tests for get_all_data failure reporting in varserver_client.py.

Every varserver request swallows its own errors and returns {}, so before this
fix an unreachable PVS or a rejected password produced {"devices": []}. That
dict is truthy, and the coordinator treated it as a successful poll:

- it saved {"devices": [cached inverters]} as the disk cache, dropping the PVS
  gateway and meters, so the next cycle's cache fallback failed validation
  ("Missing required device types: PVS");
- failed_polls / consecutive_failures never incremented;
- its re-authentication branch and "PVS Authentication Failure" notification
  were unreachable, so a wrong or changed password failed silently.
"""
from unittest.mock import AsyncMock

import pytest

from custom_components.sunpower.varserver_client import (
    VarserverClient,
    VarserverPollError,
)

# Keywords async_update_data uses to classify an exception as an auth error.
AUTH_KEYWORDS = ['401', '403', 'auth', 'unauthorized', 'forbidden',
                 'login failed', 'authentication failed']


def make_client(auth_ok, auth_status, gateway):
    client = VarserverClient(session=None, host="192.168.1.50", password="ABCDE")

    async def authenticate():
        client._last_auth_status = auth_status
        return auth_ok

    client.authenticate = authenticate
    client._build_gateway = AsyncMock(return_value=gateway)
    client._build_inverters = AsyncMock(return_value=[{"DEVICE_TYPE": "Inverter"}])
    client._build_meters = AsyncMock(return_value=[{"DEVICE_TYPE": "Power Meter"}])
    client._build_ess = AsyncMock(return_value=[])
    client._build_transfer_switches = AsyncMock(return_value=[])
    return client


def is_auth_error(exc):
    return any(k in str(exc).lower() for k in AUTH_KEYWORDS)


async def test_unreachable_pvs_raises_non_auth_error():
    """Network failure: /auth never answered, so no HTTP status."""
    client = make_client(auth_ok=False, auth_status=None, gateway=None)
    with pytest.raises(VarserverPollError) as err:
        await client.get_all_data("ZT000000000000000")
    # Must take the coordinator's ordinary failure path, never the
    # "PVS Authentication Failure" notification.
    assert not is_auth_error(err.value)


async def test_rejected_password_raises_auth_error():
    client = make_client(auth_ok=False, auth_status=401, gateway=None)
    with pytest.raises(VarserverPollError) as err:
        await client.get_all_data("ZT000000000000000")
    assert is_auth_error(err.value)


async def test_server_error_on_auth_is_not_a_password_problem():
    """A busy PVS answering /auth with 500 is not a rejected password."""
    client = make_client(auth_ok=False, auth_status=500, gateway=None)
    with pytest.raises(VarserverPollError) as err:
        await client.get_all_data("ZT000000000000000")
    assert not is_auth_error(err.value)


async def test_failed_gateway_skips_device_queries():
    """No point issuing four more 15 s-timeout queries to a PVS that is down."""
    client = make_client(auth_ok=False, auth_status=None, gateway=None)
    with pytest.raises(VarserverPollError):
        await client.get_all_data("ZT000000000000000")
    client._build_inverters.assert_not_awaited()
    client._build_meters.assert_not_awaited()


async def test_healthy_poll_returns_all_devices():
    client = make_client(auth_ok=True, auth_status=200, gateway={"DEVICE_TYPE": "PVS"})
    data = await client.get_all_data("ZT000000000000000")
    assert [d["DEVICE_TYPE"] for d in data["devices"]] == ["PVS", "Inverter", "Power Meter"]


async def test_gateway_read_after_failed_auth_still_counts():
    """If /auth hiccups but the session still reads /vars, the poll is good."""
    client = make_client(auth_ok=False, auth_status=500, gateway={"DEVICE_TYPE": "PVS"})
    data = await client.get_all_data("ZT000000000000000")
    assert data["devices"][0]["DEVICE_TYPE"] == "PVS"
