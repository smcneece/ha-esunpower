"""Constants for the Enhanced SunPower integration - WITH DIAGNOSTIC SENSORS."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfApparentPower,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfInformation,
    UnitOfPower,
    UnitOfReactivePower,
    UnitOfTemperature,
    UnitOfTime,
)

DOMAIN = "sunpower"

SUNPOWER_DESCRIPTIVE_NAMES = "use_descriptive_names"
SUNPOWER_PRODUCT_NAMES = "use_product_names"
SUNPOWER_OBJECT = "sunpower"
SUNPOWER_HOST = "host"
SUNPOWER_COORDINATOR = "coordinator"
CONF_PVS_SERIAL_LAST5 = "pvs_serial_last5"

# Authentication constants
PVS_AUTH_USERNAME = "ssm_owner"  # SunStrong Management authentication username

# Polling intervals - reduced per SunStrong guidance while keeping conservative defaults
DEFAULT_SUNPOWER_UPDATE_INTERVAL = 300  # Keep 5 min default for testing
DEFAULT_SUNVAULT_UPDATE_INTERVAL = 60
MIN_SUNPOWER_UPDATE_INTERVAL = 10  # Reduced minimum for non-battery systems
MIN_SUNVAULT_UPDATE_INTERVAL = 20  # Battery systems minimum
SUNPOWER_UPDATE_INTERVAL = "PVS_UPDATE_INTERVAL"
SUNVAULT_UPDATE_INTERVAL = "ESS_UPDATE_INTERVAL"
SETUP_TIMEOUT_MIN = 5

PVS_DEVICE_TYPE = "PVS"
INVERTER_DEVICE_TYPE = "Inverter"
METER_DEVICE_TYPE = "Power Meter"
BATTERY_DEVICE_TYPE = "ESS BMS"
ESS_DEVICE_TYPE = "Energy Storage System"
TRANSFER_SWITCH_DEVICE_TYPE = "Transfer Switch"
HUBPLUS_DEVICE_TYPE = "HUB+"
SUNVAULT_DEVICE_TYPE = "SunVault"
DIAGNOSTIC_DEVICE_TYPE = "Enhanced SunPower Diagnostics"

WORKING_STATE = "working"

SUNPOWER_BINARY_SENSORS = {
    METER_DEVICE_TYPE: {
        "unique_id": "meter",
        "sensors": {
            "METER_STATE": {
                "field": "STATE",
                "title": "{SUN_POWER}{DESCR}State",
                "device": SensorDeviceClass.POWER,
                "on_value": WORKING_STATE,
            },
        },
    },
    INVERTER_DEVICE_TYPE: {
        "unique_id": "inverter",
        "sensors": {
            "INVERTER_STATE": {
                "field": "STATE",
                "title": "{SUN_POWER}{DESCR}State",
                "device": SensorDeviceClass.POWER,
                "on_value": WORKING_STATE,
            },
        },
    },
    PVS_DEVICE_TYPE: {
        "unique_id": "pvs",
        "sensors": {
            "PVS_STATE": {
                "field": "STATE",
                "title": "{SUN_POWER}{MODEL} {SERIAL} State",
                "device": SensorDeviceClass.POWER,
                "on_value": WORKING_STATE,
            },
        },
    },
}

SUNPOWER_SENSORS = {
    PVS_DEVICE_TYPE: {
        "unique_id": "pvs",
        "sensors": {
            "PVS_LOAD": {
                "field": "dl_cpu_load",
                "title": "{SUN_POWER}{MODEL} {SERIAL} System Load",
                "unit": PERCENTAGE,
                "icon": "mdi:gauge",
                "device": None,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "PVS_ERROR_COUNT": {
                "field": "dl_err_count",
                "title": "{SUN_POWER}{MODEL} {SERIAL} Error Count",
                "unit": "",
                "icon": "mdi:alert-circle",
                "device": None,
                "state": SensorStateClass.TOTAL_INCREASING,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "PVS_COMMUNICATION_ERRORS": {
                "field": "dl_comm_err",
                "title": "{SUN_POWER}{MODEL} {SERIAL} Communication Errors",
                "unit": "",
                "icon": "mdi:network-off",
                "device": None,
                "state": SensorStateClass.TOTAL,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "PVS_SKIPPED_SCANS": {
                "field": "dl_skipped_scans",
                "title": "{SUN_POWER}{MODEL} {SERIAL} Skipped Scans",
                "unit": "",
                "icon": "mdi:network-strength-off-outline",
                "device": None,
                "state": SensorStateClass.TOTAL_INCREASING,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "PVS_SCAN_TIME": {
                "field": "dl_scan_time",
                "title": "{SUN_POWER}{MODEL} {SERIAL} Scan Time",
                "unit": UnitOfTime.SECONDS,
                "icon": "mdi:timer-outline",
                "device": SensorDeviceClass.DURATION,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "PVS_UNTRANSMITTED": {
                "field": "dl_untransmitted",
                "title": "{SUN_POWER}{MODEL} {SERIAL} Untransmitted Data",
                "unit": "",
                "icon": "mdi:radio-tower",
                "device": None,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "PVS_UPTIME": {
                "field": "dl_uptime",
                "title": "{SUN_POWER}{MODEL} {SERIAL} Uptime",
                "unit": UnitOfTime.SECONDS,
                "icon": "mdi:timer-outline",
                "device": SensorDeviceClass.DURATION,
                "state": SensorStateClass.TOTAL_INCREASING,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "PVS_MEMORY_USED": {
                "field": "dl_mem_used",
                "title": "{SUN_POWER}{MODEL} {SERIAL} Memory Used",
                "unit": UnitOfInformation.KILOBYTES,
                "icon": "mdi:memory",
                "device": SensorDeviceClass.DATA_SIZE,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "PVS_FLASH_AVAILABLE": {
                "field": "dl_flash_avail",
                "title": "{SUN_POWER}{MODEL} {SERIAL} Flash Available",
                "unit": UnitOfInformation.KILOBYTES,
                "icon": "mdi:memory",
                "device": SensorDeviceClass.DATA_SIZE,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "PVS_FIRMWARE": {
                "field": "SWVER",
                "title": "{SUN_POWER}{MODEL} {SERIAL} Firmware Version",
                "unit": None,
                "icon": "mdi:chip",
                "device": None,
                "state": None,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "PVS_RAM_USAGE_PERCENT": {
                "field": "ram_usage_percent",
                "title": "{SUN_POWER}{MODEL} {SERIAL} RAM Usage",
                "unit": PERCENTAGE,
                "icon": "mdi:memory",
                "device": None,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "PVS_FLASH_USAGE_PERCENT": {
                "field": "flash_usage_percent",
                "title": "{SUN_POWER}{MODEL} {SERIAL} Flash Usage",
                "unit": PERCENTAGE,
                "icon": "mdi:harddisk",
                "device": None,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "PVS_FLASH_WEAR": {
                "field": "flashwear_percent",
                "title": "{SUN_POWER}{MODEL} {SERIAL} Flash Wear",
                "unit": PERCENTAGE,
                "icon": "mdi:chip",
                "device": None,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
        },
    },
    METER_DEVICE_TYPE: {
        "unique_id": "meter",
        "sensors": {
            # Measurement timestamp the PVS attaches to each meter reading (msmtEps).
            # When the PVS keeps answering polls but its meter readings freeze, this
            # stops advancing while every value sensor keeps showing the old number.
            "METER_LAST_REPORTED": {
                "field": "DATATIME",
                "title": "{SUN_POWER}{DESCR}Last Reported",
                "unit": None,
                "icon": "mdi:clock-outline",
                "device": SensorDeviceClass.TIMESTAMP,
                "state": None,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "METER_FREQUENCY": {
                "field": "freq_hz",
                "title": "{SUN_POWER}{DESCR}Frequency",
                "unit": UnitOfFrequency.HERTZ,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.FREQUENCY,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "METER_NET_KWH": {
                "field": "net_ltea_3phsum_kwh",
                "title": "{SUN_POWER}{DESCR}Lifetime Power",
                "unit": UnitOfEnergy.KILO_WATT_HOUR,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.ENERGY,
                # DO NOT change to TOTAL_INCREASING. These sensors have been TOTAL since krbaker.
                # Changing state_class on sensors with existing HA statistics can reset months
                # or years of accumulated Energy Dashboard history for existing users.
                "state": SensorStateClass.TOTAL,
            },
            "METER_KW": {
                "field": "p_3phsum_kw",
                "title": "{SUN_POWER}{DESCR}Power",
                "unit": UnitOfPower.KILO_WATT,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.POWER,
                "state": SensorStateClass.MEASUREMENT,
            },
            "METER_VAR": {
                "field": "q_3phsum_kvar",
                "title": "{SUN_POWER}{DESCR}Reactive Power",
                "unit": UnitOfReactivePower.KILO_VOLT_AMPERE_REACTIVE,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.REACTIVE_POWER,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "METER_VA": {
                "field": "s_3phsum_kva",
                "title": "{SUN_POWER}{DESCR}Apparent Power",
                "unit": UnitOfApparentPower.KILO_VOLT_AMPERE,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.APPARENT_POWER,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "METER_POWER_FACTOR": {
                "field": "tot_pf_rto",
                "title": "{SUN_POWER}{DESCR}Power Factor",
                "unit": PERCENTAGE,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.POWER_FACTOR,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "METER_L1_A": {
                "field": "i1_a",
                "title": "{SUN_POWER}{DESCR}Leg 1 Amps",
                "unit": UnitOfElectricCurrent.AMPERE,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.CURRENT,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "METER_A": {
                "field": "i_a",
                "title": "{SUN_POWER}{DESCR}Amps",
                "unit": UnitOfElectricCurrent.AMPERE,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.CURRENT,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "METER_L2_A": {
                "field": "i2_a",
                "title": "{SUN_POWER}{DESCR}Leg 2 Amps",
                "unit": UnitOfElectricCurrent.AMPERE,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.CURRENT,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "METER_L1_KW": {
                "field": "p1_kw",
                "title": "{SUN_POWER}{DESCR}Leg 1 KW",
                "unit": UnitOfPower.KILO_WATT,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.POWER,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "METER_L2_KW": {
                "field": "p2_kw",
                "title": "{SUN_POWER}{DESCR}Leg 2 KW",
                "unit": UnitOfPower.KILO_WATT,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.POWER,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "METER_L1_V": {
                "field": "v1n_v",
                "title": "{SUN_POWER}{DESCR}Leg 1 Volts",
                "unit": UnitOfElectricPotential.VOLT,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.VOLTAGE,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "METER_L2_V": {
                "field": "v2n_v",
                "title": "{SUN_POWER}{DESCR}Leg 2 Volts",
                "unit": UnitOfElectricPotential.VOLT,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.VOLTAGE,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "METER_L12_V": {
                "field": "v12_v",
                "title": "{SUN_POWER}{DESCR}Supply Volts",
                "unit": UnitOfElectricPotential.VOLT,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.VOLTAGE,
                "state": SensorStateClass.MEASUREMENT,
            },
            "METER_TO_GRID": {
                "field": "neg_ltea_3phsum_kwh",
                "title": "{SUN_POWER}{DESCR}KWh To Grid",
                "unit": UnitOfEnergy.KILO_WATT_HOUR,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.ENERGY,
                # DO NOT change to TOTAL_INCREASING. See METER_NET_KWH comment above.
                "state": SensorStateClass.TOTAL,
            },
            "METER_TO_HOME": {
                "field": "pos_ltea_3phsum_kwh",
                "title": "{SUN_POWER}{DESCR}KWh To Home",
                "unit": UnitOfEnergy.KILO_WATT_HOUR,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.ENERGY,
                "state": SensorStateClass.TOTAL_INCREASING,
            },
        },
    },
    TRANSFER_SWITCH_DEVICE_TYPE: {
        "unique_id": "transfer_switch",
        "sensors": {
            "TS_MAIN_BREAKER_STATE": {
                "field": "mid_state",
                "title": "{SUN_POWER}Transfer Switch {SERIAL} Main Breaker State",
                "unit": None,
                "icon": "mdi:electric-switch",
                "device": None,
                "state": None,
            },
            "TS_PV_DISCONNECT_STATE": {
                "field": "pvd1_state",
                "title": "{SUN_POWER}Transfer Switch {SERIAL} PV Disconnect State",
                "unit": None,
                "icon": "mdi:solar-power",
                "device": None,
                "state": None,
            },
            "TS_TEMPERATURE": {
                "field": "temperature_c",
                "title": "{SUN_POWER}Transfer Switch {SERIAL} Temperature",
                "unit": UnitOfTemperature.CELSIUS,
                "icon": "mdi:thermometer",
                "device": SensorDeviceClass.TEMPERATURE,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "TS_GRID_VOLTAGE_L1": {
                "field": "v1n_grid_v",
                "title": "{SUN_POWER}Transfer Switch {SERIAL} Grid Voltage L1",
                "unit": UnitOfElectricPotential.VOLT,
                "icon": "mdi:transmission-tower",
                "device": SensorDeviceClass.VOLTAGE,
                "state": SensorStateClass.MEASUREMENT,
            },
            "TS_GRID_VOLTAGE_L2": {
                "field": "v2n_grid_v",
                "title": "{SUN_POWER}Transfer Switch {SERIAL} Grid Voltage L2",
                "unit": UnitOfElectricPotential.VOLT,
                "icon": "mdi:transmission-tower",
                "device": SensorDeviceClass.VOLTAGE,
                "state": SensorStateClass.MEASUREMENT,
            },
            "TS_LOAD_VOLTAGE_L1": {
                "field": "v1n_v",
                "title": "{SUN_POWER}Transfer Switch {SERIAL} Load Voltage L1",
                "unit": UnitOfElectricPotential.VOLT,
                "icon": "mdi:home-lightning-bolt",
                "device": SensorDeviceClass.VOLTAGE,
                "state": SensorStateClass.MEASUREMENT,
            },
            "TS_LOAD_VOLTAGE_L2": {
                "field": "v2n_v",
                "title": "{SUN_POWER}Transfer Switch {SERIAL} Load Voltage L2",
                "unit": UnitOfElectricPotential.VOLT,
                "icon": "mdi:home-lightning-bolt",
                "device": SensorDeviceClass.VOLTAGE,
                "state": SensorStateClass.MEASUREMENT,
            },
            "TS_SUPPLY_VOLTAGE": {
                "field": "v_supply_v",
                "title": "{SUN_POWER}Transfer Switch {SERIAL} Supply Voltage",
                "unit": UnitOfElectricPotential.VOLT,
                "icon": "mdi:lightning-bolt",
                "device": SensorDeviceClass.VOLTAGE,
                "state": SensorStateClass.MEASUREMENT,
            },
        },
    },
    INVERTER_DEVICE_TYPE: {
        "unique_id": "inverter",
        "sensors": {
            "INVERTER_NET_KWH": {
                "field": "ltea_3phsum_kwh",
                "title": "{SUN_POWER}Inverter {SERIAL} Lifetime Power",
                "unit": UnitOfEnergy.KILO_WATT_HOUR,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.ENERGY,
                # DO NOT change to TOTAL_INCREASING. See METER_NET_KWH comment above.
                "state": SensorStateClass.TOTAL,
                "suggested_display_precision": 3,
            },
            "INVERTER_KW": {
                "field": "p_3phsum_kw",
                "title": "{SUN_POWER}{DESCR}Power",
                "unit": UnitOfPower.KILO_WATT,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.POWER,
                "state": SensorStateClass.MEASUREMENT,
            },
            "INVERTER_VOLTS": {
                "field": "vln_3phavg_v",
                "title": "{SUN_POWER}{DESCR}Voltage",
                "unit": UnitOfElectricPotential.VOLT,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.VOLTAGE,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "INVERTER_AMPS": {
                "field": "i_3phsum_a",
                "title": "{SUN_POWER}{DESCR}Amps",
                "unit": UnitOfElectricCurrent.AMPERE,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.CURRENT,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
                "suggested_display_precision": 3,
            },
            "INVERTER_MPPT1_KW": {
                "field": "p_mppt1_kw",
                "title": "{SUN_POWER}{DESCR}MPPT KW",
                "unit": UnitOfPower.KILO_WATT,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.POWER,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "INVERTER_MPPT_V": {
                "field": "v_mppt1_v",
                "title": "{SUN_POWER}{DESCR}MPPT Volts",
                "unit": UnitOfElectricPotential.VOLT,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.VOLTAGE,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "INVERTER_MPPT_A": {
                "field": "i_mppt1_a",
                "title": "{SUN_POWER}{DESCR}MPPT Amps",
                "unit": UnitOfElectricCurrent.AMPERE,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.CURRENT,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
                "suggested_display_precision": 3,
            },
            "INVERTER_TEMPERATURE": {
                "field": "t_htsnk_degc",
                "title": "{SUN_POWER}{DESCR}Temperature",
                "unit": UnitOfTemperature.CELSIUS,
                "icon": "mdi:thermometer",
                "device": SensorDeviceClass.TEMPERATURE,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "INVERTER_FREQUENCY": {
                "field": "freq_hz",
                "title": "{SUN_POWER}{DESCR}Frequency",
                "unit": UnitOfFrequency.HERTZ,
                "icon": "mdi:flash",
                "device": SensorDeviceClass.FREQUENCY,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "INVERTER_LAST_REPORTED": {
                "field": "DATATIME",
                "title": "{SUN_POWER}{DESCR}Last Reported",
                "unit": None,
                "icon": "mdi:clock-outline",
                "device": SensorDeviceClass.TIMESTAMP,
                "state": None,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
        },
    },
    # NEW: Diagnostic sensors for dashboard monitoring
    DIAGNOSTIC_DEVICE_TYPE: {
        "unique_id": "diagnostics",
        "sensors": {
            "POLLING_INTERVAL": {
                "field": "polling_interval_seconds",
                "title": "Polling Interval",
                "unit": UnitOfTime.SECONDS,
                "icon": "mdi:timer-outline",
                "device": SensorDeviceClass.DURATION,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "POLL_SUCCESS_RATE": {
                "field": "poll_success_rate",
                "title": "Poll Success Rate",
                "unit": PERCENTAGE,
                "icon": "mdi:check-circle",
                "device": None,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "TOTAL_POLLS": {
                "field": "total_polls",
                "title": "Total Polls",
                "unit": "",
                "icon": "mdi:counter",
                "device": None,
                "state": SensorStateClass.TOTAL_INCREASING,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "CONSECUTIVE_FAILURES": {
                "field": "consecutive_failures",
                "title": "Consecutive Poll Failures",
                "unit": "",
                "icon": "mdi:alert-circle",
                "device": None,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "LAST_SUCCESSFUL_POLL": {
                "field": "last_successful_poll",
                "title": "Last Successful Poll",
                "unit": None,
                "icon": "mdi:clock-check",
                "device": None,
                "state": None,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "AVERAGE_RESPONSE_TIME": {
                "field": "average_response_time",
                "title": "Average Response Time",
                "unit": UnitOfTime.SECONDS,
                "icon": "mdi:speedometer",
                "device": SensorDeviceClass.DURATION,
                "state": SensorStateClass.MEASUREMENT,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "ACTIVE_INVERTERS": {
                "field": "active_inverters",
                "title": "Active Inverters",
                "unit": "",
                "icon": "mdi:solar-panel",
                "device": None,
                "state": None,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
            "POLLING_STATUS": {
                "field": "polling_status",
                "title": "Polling Status",
                "unit": None,
                "icon": "mdi:sync",
                "device": None,
                "state": None,
                "entity_category": EntityCategory.DIAGNOSTIC,
            },
        },
    },
}

# Live data WebSocket constants
CONF_ENABLE_LIVE_DATA = "enable_live_data"
CONF_LIVE_DATA_THRESHOLD = "live_data_threshold"
CONF_LIVE_DATA_WRITE_INTERVAL = "live_data_write_interval"
DEFAULT_LIVE_DATA_THRESHOLD = 0.05  # kW - minimum change to trigger a state write
DEFAULT_LIVE_DATA_WRITE_INTERVAL = 1  # seconds between HA state writes for power sensors

# Var names for power sensors - threshold filtering applies to these
LIVEDATA_POWER_VAR_NAMES = frozenset({
    "/sys/livedata/pv_p",
    "/sys/livedata/net_p",
    "/sys/livedata/site_load_p",
    "/sys/livedata/ess_p",
})

# Live data sensor definitions (new firmware only, under virtual "PVS Live Data" device)
# battery_only=True: only created when battery system detected
# enabled_default=False: entity disabled in registry by default
LIVEDATA_SENSORS = [
    {
        "key": "production_power",
        "var_name": "/sys/livedata/pv_p",
        "title": "Production Power",
        "unit": UnitOfPower.KILO_WATT,
        "icon": "mdi:solar-power",
        "device_class": SensorDeviceClass.POWER,
        "state_class": SensorStateClass.MEASUREMENT,
        "suggested_display_precision": 3,
        "battery_only": False,
        "enabled_default": True,
    },
    {
        "key": "production_energy",
        "var_name": "/sys/livedata/pv_en",
        "title": "Production Energy",
        "unit": UnitOfEnergy.KILO_WATT_HOUR,
        "icon": "mdi:solar-power",
        "device_class": SensorDeviceClass.ENERGY,
        # Deliberately None, not a fixable gap. The original Live Data design
        # (Summaries/livedata-plan.md) treats the *_en fields as session/running
        # totals rather than lifetime counters and says explicitly they are not
        # suitable for the Energy Dashboard. (Observed 2026-09-28 over about 10
        # hours: they did not reset across four WebSocket connects, one of them
        # an HA restart, and their values are lifetime scale, Production Energy
        # matches the ...p meter's lifetime kWh exactly, so they are likely
        # lifetime counters. A PVS reboot was not tested.) They stay unclassed because the
        # regular polled lifetime kWh sensors (from varserver) already provide
        # the same values, so classing these adds nothing except a second way
        # to pick the Energy Dashboard kWh source, matching README.md's
        # documented setup. See issue #98 for the incident that temporarily
        # added TOTAL/TOTAL_INCREASING here in error.
        "state_class": None,
        "suggested_display_precision": 3,
        "battery_only": False,
        "enabled_default": True,
    },
    {
        "key": "net_power",
        "var_name": "/sys/livedata/net_p",
        "title": "Net Power",
        "unit": UnitOfPower.KILO_WATT,
        "icon": "mdi:transmission-tower",
        "device_class": SensorDeviceClass.POWER,
        "state_class": SensorStateClass.MEASUREMENT,
        "suggested_display_precision": 3,
        "battery_only": False,
        "enabled_default": True,
    },
    {
        "key": "net_energy",
        "var_name": "/sys/livedata/net_en",
        "title": "Net Energy",
        "unit": UnitOfEnergy.KILO_WATT_HOUR,
        "icon": "mdi:transmission-tower",
        "device_class": SensorDeviceClass.ENERGY,
        # Deliberately None. See the identical comment on production_energy above.
        "state_class": None,
        "suggested_display_precision": 3,
        "battery_only": False,
        "enabled_default": True,
    },
    {
        "key": "site_load_power",
        "var_name": "/sys/livedata/site_load_p",
        "title": "Site Load Power",
        "unit": UnitOfPower.KILO_WATT,
        "icon": "mdi:home-lightning-bolt",
        "device_class": SensorDeviceClass.POWER,
        "state_class": SensorStateClass.MEASUREMENT,
        "suggested_display_precision": 3,
        "battery_only": False,
        "enabled_default": True,
    },
    {
        "key": "site_load_energy",
        "var_name": "/sys/livedata/site_load_en",
        "title": "Site Load Energy",
        "unit": UnitOfEnergy.KILO_WATT_HOUR,
        "icon": "mdi:home-lightning-bolt",
        "device_class": SensorDeviceClass.ENERGY,
        # Deliberately None. See the identical comment on production_energy above.
        "state_class": None,
        "suggested_display_precision": 3,
        "battery_only": False,
        "enabled_default": True,
    },
    {
        "key": "battery_power",
        "var_name": "/sys/livedata/ess_p",
        "title": "Battery Power",
        "unit": UnitOfPower.KILO_WATT,
        "icon": "mdi:battery-charging",
        "device_class": SensorDeviceClass.POWER,
        "state_class": SensorStateClass.MEASUREMENT,
        "suggested_display_precision": 3,
        "battery_only": True,
        "enabled_default": True,
    },
    {
        "key": "battery_energy",
        "var_name": "/sys/livedata/ess_en",
        "title": "Battery Energy",
        "unit": UnitOfEnergy.KILO_WATT_HOUR,
        "icon": "mdi:battery-charging",
        "device_class": SensorDeviceClass.ENERGY,
        # Deliberately None. See the identical comment on production_energy above.
        "state_class": None,
        "suggested_display_precision": 3,
        "battery_only": True,
        "enabled_default": True,
    },
    {
        "key": "battery_soc",
        "var_name": "/sys/livedata/soc",
        "title": "Battery State of Charge",
        "unit": PERCENTAGE,
        "icon": "mdi:battery",
        "device_class": SensorDeviceClass.BATTERY,
        "state_class": SensorStateClass.MEASUREMENT,
        "suggested_display_precision": 1,
        "battery_only": True,
        "enabled_default": True,
    },
    {
        "key": "backup_time_remaining",
        "var_name": "/sys/livedata/backupTimeRemaining",
        "title": "Backup Time Remaining",
        "unit": UnitOfTime.MINUTES,
        "icon": "mdi:timer-outline",
        "device_class": SensorDeviceClass.DURATION,
        "state_class": None,
        "suggested_display_precision": None,
        "battery_only": True,
        "enabled_default": True,
    },
    {
        "key": "mid_state",
        "var_name": "/sys/livedata/midstate",
        "title": "MID State",
        "unit": None,
        "icon": "mdi:electric-switch",
        "device_class": None,
        "state_class": None,
        "suggested_display_precision": None,
        "battery_only": True,
        "enabled_default": True,
    },
    {
        "key": "data_timestamp",
        "var_name": "/sys/livedata/time",
        "title": "Data Timestamp",
        "unit": None,
        "icon": "mdi:clock-outline",
        "device_class": SensorDeviceClass.TIMESTAMP,
        "state_class": None,
        "suggested_display_precision": None,
        "battery_only": False,
        "enabled_default": False,  # Changes every second; disable by default to avoid database bloat
        "entity_category": EntityCategory.DIAGNOSTIC,
    },
]

# NOTE: Battery/SunVault sensors moved to battery_handler.py for better organization