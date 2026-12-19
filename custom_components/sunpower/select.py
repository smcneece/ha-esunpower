"""Select platform for SunPower battery control."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .data_processor import mask_pvs_serial

_LOGGER = logging.getLogger(__name__)


async def _raise_unconfirmed(coordinator, what: str, option: str) -> None:
    """Report a write the PVS did not confirm, then raise so callers see it.

    set_var() returns False when the PVS gives no confirmation, for example a
    timeout while its data service is hung (issue #112). The change can still
    take effect, so refresh first to show the PVS's real value, and word the
    error as "not confirmed" rather than "failed". Raising makes the select
    action fail, so automations can see it and retry.
    """
    _LOGGER.warning(
        "The PVS did not confirm the %s change to %s. It may not have been applied",
        what, option,
    )
    await coordinator.async_request_refresh()
    raise HomeAssistantError(
        f"The PVS did not confirm the {what} change to {option}. "
        "It may not have been applied, check the current value and try again."
    )

# Battery mode mapping: Friendly name -> API value
# Labels match SunStrong app modes exactly based on user reports.
# BACKUP_ONLY = "Reserve" in SunStrong (confirmed calvinshih90, April 2026).
# TARIFF_OPTIMIZER is a firmware-internal holding state at SOC limits, not user-selectable
# but must be recognized for display when the PVS reports it as the current mode.
BATTERY_MODE_MAP = {
    "Self Supply": "SELF_CONSUMPTION",
    "Cost Savings": "ENERGY_ARBITRAGE",
    "Reserve": "BACKUP_ONLY",
}

# Reverse mapping: API value -> Friendly name.
# Includes TARIFF_OPTIMIZER for display only - firmware sets this automatically,
# it is not listed in BATTERY_MODE_MAP so users cannot select it directly.
BATTERY_MODE_REVERSE = {v: k for k, v in BATTERY_MODE_MAP.items()}
BATTERY_MODE_REVERSE["TARIFF_OPTIMIZER"] = "Tariff Optimizer"

# Minimum reserve percentage options
RESERVE_PERCENTAGE_OPTIONS = [
    "5%", "10%", "15%", "20%", "25%", "30%", "35%", "40%", "45%", "50%",
    "55%", "60%", "65%", "70%", "75%", "80%", "85%", "90%", "95%", "100%"
]


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up SunPower select entities."""
    sunpower_state = hass.data[DOMAIN][config_entry.entry_id]
    coordinator = sunpower_state["coordinator"]

    # Check if system has battery (ESS device)
    # Check coordinator.data keys for battery device types
    has_battery = False
    if coordinator.data:
        for device_type in coordinator.data.keys():
            if device_type in ("ESS", "Battery", "ESS BMS", "Energy Storage System", "SunVault"):
                has_battery = True
                _LOGGER.debug("Battery system detected: %s", device_type)
                break

    # Only create battery control selects if battery system is present
    if not has_battery:
        _LOGGER.debug("No battery system detected, skipping battery control selects")
        return

    # Get PVS serial and check for new firmware
    pvs_serial = config_entry.unique_id
    varserver_client = sunpower_state.get("varserver_client")

    # Battery control only works with new firmware (varserver)
    if not varserver_client:
        _LOGGER.warning("Battery control requires new firmware (varserver), skipping selects")
        return

    entities = []

    # Create battery mode select
    battery_mode_select = SunPowerBatteryModeSelect(
        coordinator, config_entry, pvs_serial, varserver_client
    )
    entities.append(battery_mode_select)

    # Create minimum reserve percentage select
    reserve_percentage_select = SunPowerReservePercentageSelect(
        coordinator, config_entry, pvs_serial, varserver_client
    )
    entities.append(reserve_percentage_select)

    async_add_entities(entities)
    _LOGGER.info("Created %d battery control select(s) for PVS %s", len(entities), mask_pvs_serial(pvs_serial))


class SunPowerBatteryModeSelect(CoordinatorEntity, SelectEntity):
    """Select entity for SunVault battery control mode."""

    def __init__(
        self,
        coordinator,
        config_entry: ConfigEntry,
        pvs_serial: str,
        varserver_client
    ) -> None:
        """Initialize the battery mode select."""
        super().__init__(coordinator)
        self.config_entry = config_entry
        self._pvs_serial = pvs_serial
        self._client = varserver_client
        self._attr_name = "Battery Control Mode"
        self._attr_unique_id = f"{pvs_serial}_battery_control_mode"
        self._attr_icon = "mdi:battery-sync"
        # Include Tariff Optimizer for display when firmware sets it automatically.
        # It is not in BATTERY_MODE_MAP so it cannot be written back via this entity.
        self._attr_options = list(BATTERY_MODE_MAP.keys()) + ["Tariff Optimizer"]

    @property
    def current_option(self) -> str | None:
        """Return the current battery mode."""
        # Read control_mode from coordinator data (populated during battery config polling)
        if not self.coordinator.data or "battery_config" not in self.coordinator.data:
            return None

        control_mode = self.coordinator.data["battery_config"].get("control_mode")
        if not control_mode:
            return None

        # Convert API value to friendly name
        return BATTERY_MODE_REVERSE.get(control_mode, None)

    async def async_select_option(self, option: str) -> None:
        """Change the battery mode."""
        if option == "Tariff Optimizer":
            _LOGGER.warning("Tariff Optimizer is set automatically by the firmware and cannot be selected directly")
            return
        if option not in BATTERY_MODE_MAP:
            _LOGGER.error("Invalid battery mode option: %s", option)
            return

        api_value = BATTERY_MODE_MAP[option]
        _LOGGER.info("Setting battery mode to %s (%s)", option, api_value)

        try:
            confirmed = await self._client.set_var(
                "/ess/config/dcm/mode_param/control_mode", api_value
            )
        except Exception as e:
            _LOGGER.error("❌ Failed to set battery mode to %s: %s", option, e)
            raise

        if not confirmed:
            await _raise_unconfirmed(self.coordinator, "battery mode", option)

        _LOGGER.info("Battery mode set to %s successfully", option)

        # Refresh coordinator data to update current_option
        # Note: PVS may take a moment to apply the change, especially if battery
        # state (low charge) prevents the mode from being applied
        await self.coordinator.async_request_refresh()

    @property
    def device_info(self):
        """Return device info to link this select to the existing PVS device."""
        return {
            "identifiers": {(DOMAIN, self._pvs_serial)},
        }


class SunPowerReservePercentageSelect(CoordinatorEntity, SelectEntity):
    """Select entity for SunVault minimum reserve percentage."""

    def __init__(
        self,
        coordinator,
        config_entry: ConfigEntry,
        pvs_serial: str,
        varserver_client
    ) -> None:
        """Initialize the reserve percentage select."""
        super().__init__(coordinator)
        self.config_entry = config_entry
        self._pvs_serial = pvs_serial
        self._client = varserver_client
        self._attr_name = "Battery Reserve Percentage"
        self._attr_unique_id = f"{pvs_serial}_battery_reserve_percentage"
        self._attr_icon = "mdi:battery-lock"

    @property
    def current_option(self) -> str | None:
        """Return the current reserve percentage."""
        # Read min_customer_soc from coordinator data if available
        # This is populated during battery config polling
        if not self.coordinator.data or "battery_config" not in self.coordinator.data:
            return None

        min_soc = self.coordinator.data["battery_config"].get("min_customer_soc")
        if min_soc is None:
            return None

        # Convert 0.20 to "20%". round() rather than int(): float multiplication
        # gives 0.29 * 100 == 28.999999999999996, which int() truncates to "28%".
        percentage = round(float(min_soc) * 100)
        return f"{percentage}%"

    @property
    def options(self) -> list[str]:
        """Return the selectable reserve percentages.

        The PVS accepts any percentage, and the SunStrong app sets it with a
        continuous slider, so min_customer_soc is easily left on a value that
        is not one of our 5% steps (39% seen in the field, aiming for 40%).
        Home Assistant renders a select as unknown when current_option is
        absent from options, so fold the value the device actually reports
        into the list when it falls off the grid.
        """
        current = self.current_option
        if current is None or current in RESERVE_PERCENTAGE_OPTIONS:
            return RESERVE_PERCENTAGE_OPTIONS
        return sorted(
            [*RESERVE_PERCENTAGE_OPTIONS, current],
            key=lambda option: int(option.rstrip("%")),
        )

    async def async_select_option(self, option: str) -> None:
        """Change the minimum reserve percentage."""
        if option not in self.options:
            _LOGGER.error("Invalid reserve percentage option: %s", option)
            return

        # Convert "20%" to 0.20
        percentage_value = int(option.rstrip('%')) / 100.0
        _LOGGER.info("Setting battery reserve percentage to %s (%.2f)", option, percentage_value)

        try:
            confirmed = await self._client.set_var(
                "/ess/config/dcm/control_param/min_customer_soc",
                f"{percentage_value:.2f}"
            )
        except Exception as e:
            _LOGGER.error("❌ Failed to set battery reserve percentage to %s: %s", option, e)
            raise

        if not confirmed:
            await _raise_unconfirmed(self.coordinator, "battery reserve percentage", option)

        # Warn if setting reserve to 100% (battery will never discharge)
        if percentage_value >= 1.0:
            _LOGGER.warning("Battery reserve set to 100%% - battery will not discharge for home use")
        _LOGGER.info("Battery reserve percentage set to %s successfully", option)

        # Refresh coordinator data
        await self.coordinator.async_request_refresh()

    @property
    def device_info(self):
        """Return device info to link this select to the existing PVS device."""
        return {
            "identifiers": {(DOMAIN, self._pvs_serial)},
        }
