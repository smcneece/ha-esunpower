# Changelog

All notable changes to the Enhanced SunPower Home Assistant Integration will be documented in this file.


## [v2026.12.4] - 2026-12-22

### Bug Fix: Battery Controls Could Show an Old Value After an Unconfirmed Change

Follow-up to [issue #112](https://github.com/smcneece/ha-esunpower/issues/112). The v2026.12.3 notes said the select re-reads the current value from the PVS after an unconfirmed change. In most cases it didn't: the refresh was answered from the integration's cache, so the old value stayed until the next poll even if the change had been applied. During a PVS data service hang, that refresh could also hold up the error by a couple of minutes.

The changed setting is now read directly from the PVS, and the error comes back sooner. The PVS itself can take several minutes to show a changed setting, so an old value right after the error still doesn't prove the change failed. The error message now says so.

### Bug Fix: Battery Controls Showed Unknown for Several Minutes After a Restart

Reported by @zz1049 in issue #112. After a Home Assistant restart or an integration reload, **Battery Mode** and **Battery Reserve Percentage** could read unknown until the first full poll, about 5 minutes at the default polling interval. The integration starts from its saved data when that is recent, and the battery settings aren't part of it. They're now read from the PVS at startup in that case.

## [v2026.12.3] - 2026-12-19

### Bug Fix: Battery Control Changes Now Report When the PVS Doesn't Confirm Them

Reported in [issue #112](https://github.com/smcneece/ha-esunpower/issues/112) by @zz1049. When the PVS didn't confirm a change to **Battery Mode** or **Battery Reserve Percentage**, for example because the request timed out while its data service was hung, the integration still logged the change as "set successfully" and the action finished normally, so automations treated it as sent.

Now an unconfirmed change makes the select action fail with "The PVS did not confirm the ... change" and logs a warning. The change can still take effect after a timeout, and the select can keep showing the old value until the next poll, so an old value right after the error doesn't prove the change failed. Changes the PVS confirms work exactly as before.

## [v2026.12.2] - 2026-12-07

### Bug Fix: Dead Inverters Now Trigger the Persistent Inverter Alert

**Contributor:** Special thanks to [@aiden0rchad](https://github.com/aiden0rchad) for the analysis, fix, and test coverage (PR #109)

The 24-hour "PERSISTENT INVERTER ISSUE" alert could effectively never fire. An inverter counted as working whenever it had a last-reported timestamp, and a dead one always did: the PVS kept listing it with its old timestamp, or the integration restored it from the cache with that timestamp intact. A dead inverter just showed 0 power with its State sensor still on.

An inverter now counts as working only while its last report is within an hour of the most recent report from the other inverters on the same PVS. Inverters are compared with each other rather than with the clock, so nights (when all inverters stop together) and a PVS that stops updating everything at once don't flag anything. An inverter that wakes a few minutes after the others at sunrise is not reported, and the existing 24-hour wait still applies before any alert is sent. Systems with a single inverter are unchanged.

This alert is sent regardless of your notification settings. If you already have an inverter that stopped reporting, expect one alert about 24 hours after updating, and again about 24 hours after each Home Assistant restart until it's fixed. An array covered by snow or heavy shade for more than a day, while your other inverters keep reporting, can also trigger it.

## [v2026.12.1] - 2026-12-01

### Bug Fix: A Poll That Couldn't Reach the PVS Was Treated as a Success

**Contributor:** Special thanks to [@aiden0rchad](https://github.com/aiden0rchad) for the diagnosis, fix, and test coverage (PR #106)

When the PVS was unreachable or rejected the password, the varserver client quietly returned an empty device list, and the integration treated that as a successful poll. During an outage this overwrote the local cache with data missing the PVS and meters, so after the first failed poll the entities went unavailable instead of holding their last values, and a Home Assistant restart during the outage created no entities. The failure counters on the Diagnostics device also stayed at zero, and a wrong or changed password never raised the "PVS Authentication Failure" notification.

A poll that can't read the PVS gateway now counts as a failure. A rejected password (HTTP 401 or 403) takes the existing re-authentication and notification path, anything else (timeouts, network errors, a busy PVS) is counted as an ordinary failure and falls back to the intact cache. A failed poll also no longer sends four more device queries to a PVS that is already not answering.

### Improvement: Power Meters Report When Their Readings Freeze

**Contributor:** Special thanks to [@aiden0rchad](https://github.com/aiden0rchad) for finding this on a live system, the fix, and test coverage (PR #105)

A PVS can keep answering polls normally while serving the same power meter readings for hours, and nothing in the integration noticed. Two changes:

- Each real power meter now has a **Last Reported** diagnostic sensor, the PVS's own timestamp for the meter's latest reading, the same as inverters already have. The virtual production meter doesn't get one.
- If a meter's timestamp hasn't advanced for 15 minutes, its **State** binary sensor turns off and one warning is logged. It turns back on, with one info line in the log, as soon as a new reading arrives. Meters stamp a reading every 5 minutes day and night, so 15 minutes allows for two missed readings.

No sensor values change, the integration only reports the freeze. Inverters are not checked, since they normally stop reporting overnight when the panels aren't producing.

### Bug Fix: Missing PVS Values No Longer Published as 0

**Contributor:** Special thanks to [@aiden0rchad](https://github.com/aiden0rchad) for the analysis, fix, and test coverage (PR #108)

When a value was missing from a PVS response, for example because one of the PVS gateway requests timed out while the others answered, the integration filled in 0 and published it as a real reading. Now the value is left out for that poll and the sensor keeps its last reading. This covers:

- PVS **Uptime**, **System Load**, **RAM Usage** and **Flash Usage**. A 0 recorded a reboot that never happened, or 0% flash usage, and also reset the once-a-day throttle on the flash memory alert.
- Inverter and power meter **Lifetime Power**. A 0 would have shown in the Energy Dashboard as the counter dropping to zero and coming back.
- The virtual production meter's **Lifetime Power**. If any inverter's lifetime value is missing, the total is skipped for that poll instead of publishing a sum that's short by that inverter's whole production.

Values the PVS does return are published exactly as before, including a real 0. Instantaneous readings like power, voltage and temperature are unchanged.

### Bug Fix: Meter Reactive and Apparent Power Showed the Wrong Unit

**Contributor:** Special thanks to [@aiden0rchad](https://github.com/aiden0rchad) for spotting and verifying this (PR #107)

The power meters' **Reactive Power** and **Apparent Power** sensors were labelled var and VA, but the PVS reports them in kvar and kVA, so they appeared 1000 times too small. The integration now reports them as kvar and kVA. On existing installs Home Assistant keeps showing var and VA and converts the value, so for example a reading that used to show 2.65 var now correctly shows 2652 var. New installs show kvar and kVA. To display kvar and kVA on an existing install, change the unit in each sensor's settings. Entity IDs don't change, and long-term statistics continue, but readings recorded before this version stay 1000 times too small.

## [v2026.11.2] - 2026-11-14

### Improvement: PVS Host Can Be a Hostname

Requested in [issue #102](https://github.com/smcneece/ha-esunpower/issues/102) by @topshelf510. Setup and Configure now accept a hostname such as `sunpower-pvs.home.arpa` for the PVS host, not only an IP address. With local DNS, a changed PVS address then only needs a DNS update instead of a Configure change. Hostnames are checked strictly (letters, digits, and hyphens, with an optional `:port`), and stored in lowercase. An IP with a DHCP reservation is still the simplest and most reliable setup. If you switch an existing install from an IP to a hostname, the first poll starts with an empty local cache, which refills on the next successful poll.

### Improvement: Configure Changes Apply Without a Manual Reload

Finishing Configure now reloads the integration automatically, using Home Assistant's own reload for options dialogs (`OptionsFlowWithReload`). Turning WebSocket Live Data on or off, changing the PVS address, password, polling interval, or notification settings all take effect right away, with no manual reload or restart. Finishing Configure without changing anything does not reload. The Polling Interval and Polling Enabled controls on the device page still apply live without a reload. The first time you save Configure after updating, it reloads once even if nothing changed, because the PVS address and polling interval are now also stored with the other options.

### Bug Fix: Polling Interval Changed in Configure Could Be Ignored

Configure saved the polling interval in one place, but the integration reads it from another first, which is where the Polling Interval control on the device page saves it. If you had ever used that control, later interval changes made in Configure were silently ignored. Both now save to the same place.

### Bug Fix: Diagnostics File Included the PVS IP Address

The PVS address was already redacted from the diagnostics download, but the integration entry's title ("Enhanced SunPower PVS" followed by the IP address) was not. The title is now redacted too.

### Internal

- The varserver client now separates request parameters with `&`. Every request today sends a single parameter, so nothing changes on the wire, but a future request with two parameters would otherwise have been sent malformed.
- Removed the unused `async_reload_entry` function.

### Documentation

- TROUBLESHOOTING.md: the Live Data section now says Configure reloads the integration automatically, with a manual reload as the fallback.

## [v2026.11.1] - 2026-11-11

### Improvement: PVS Password Is Checked Before It Is Saved

The setup flow and Configure used to save any 5 character password without trying it. A wrong one only showed up later as repeated poll failures. Both now log in to the PVS with the entered password and read a value from it before saving. If the PVS rejects it, the form shows "The PVS rejected this password" and nothing is changed. If the PVS can't be reached at all while you're in Configure, the check is skipped and your changes save as before.

### Improvement: Configure Won't Point an Entry at a Different PVS

Changing the PVS address in Configure now checks the serial number of the PVS at the new address. If it doesn't match the PVS this entry was set up with, the form shows an error instead of saving. Without this, a typo or a reassigned IP address could merge another PVS's devices into this entry's devices and history. To monitor a second PVS, add it as a separate integration entry.

### Documentation

- New [MIGRATION_FROM_SUNSTRONG.md](MIGRATION_FROM_SUNSTRONG.md): how to move from SunStrong's PVS integration and keep sensor history and the Energy Dashboard, with a full sensor mapping table. Linked from the README Installation section.
- TROUBLESHOOTING.md: the Live Data Energy sensors paragraph now notes the values also held across two PVS reboots in testing, still on one system, so the polled lifetime sensors remain the recommendation.

## [v2026.10.1] - 2026-10-01

### Bug Fix: WebSocket Live Data Sensors Stay Unavailable After Turning It On Until a Reload

**Contributor:** Special thanks to [@ratm](https://github.com/ratm) for the report, diagnosis, and the logging fix with test coverage (issue #99, PR #100)

Turning WebSocket Live Data on in Configure created the Live Data sensors on the next poll, but the live connection to the PVS is only started when the integration loads. With no connection and nothing telling the PVS to broadcast, the sensors sat Unavailable and nothing was written to the log. Reloading the integration fixed it.

The Live Data sensors are no longer created until the live connection exists. If Live Data is on but the connection isn't running, a single warning now appears in the log asking you to reload the integration. The Live Data options text and TROUBLESHOOTING.md now say to reload the integration after turning Live Data on or off (Settings, Devices & Services, the three-dot menu on the integration, Reload). A full Home Assistant restart is not needed. Nothing changes if Live Data is off, or if it was already on when the integration loaded.

### Improvement: Live Data Now Logs When the PVS Isn't Broadcasting

Three silent failures now log a warning:
- The request to turn on the PVS telemetry broadcast could not be confirmed (the log names `/sys/telemetryws/enable` and suggests a reload).
- A connection to the PVS was made but it never sent any data. This is warned once per silent stretch, and only when a connection has never received a frame, so the ordinary quiet periods and session reconnects on a healthy system stay out of the log.
- Live Data is enabled but there is no PVS client to run it.

### Documentation

- README: added the Live Data Write Interval setting to the configuration options table.
- TROUBLESHOOTING.md: new section for Live Data sensors that are missing or unavailable after turning it on. Clarified how Live Data Net Power relates to the polled `...c` meter, and added the reconnect and PVS reboot test results to the Live Data Energy sensors paragraph.

## [v2026.9.5] - 2026-09-28

### Correction: v2026.9.4 Over-Applied the state_class Fix to Live Data Energy Sensors

v2026.9.4 added `state_class` to both the power and energy Live Data sensors. The power sensors (Production, Net, Site Load, Battery Power, plus Battery State of Charge) were correct and stay `measurement`. The four energy sensors (Production, Net, Site Load, and Battery Energy) should not have been changed: this feature's original design notes treat them as session/running totals rather than lifetime counters and say explicitly not to use them for the Energy Dashboard, and that was never meant to change. Giving them a `state_class` made them selectable as an Energy Dashboard kWh source, which risks unreliable long-term statistics. Reverted to `state_class: None` for all four. Use the existing polled lifetime kWh sensors for Energy Dashboard energy sources, as this project's README has always recommended, this correction does not change that guidance.

The v2026.9.4 entry below also said Net Power and Site Load Power had no equivalent elsewhere in this integration. That was wrong. Comparing recorded values, Live Data Net Power is the same reading as the `...c` meter's Power sensor, Production Power/Energy match the `...p` meter's Power/Lifetime Power, and Site Load is Production plus Net. Live Data doesn't add new measurements, it just updates about every second, while the regular sensors only change as often as the PVS refreshes those values (about every 5 minutes for most, regardless of polling interval). TROUBLESHOOTING.md now has a table of which Live Data sensor matches which polled sensor.

## [v2026.9.4] - 2026-09-27

### Bug Fix: WebSocket Live Data Power/Energy Sensors Missing state_class

Reported in [issue #98](https://github.com/smcneece/ha-esunpower/issues/98) by @mvcl. WebSocket Live Data's power and energy sensors (Production, Net, Site Load, and Battery) had no `state_class` set, which meant Home Assistant's Energy Dashboard couldn't offer them as a grid/solar/battery power source (that picker only lists `measurement`-class sensors), and Home Assistant recorded no long-term statistics for any of them. Net Power and Site Load Power have no other Energy Dashboard-eligible equivalent in this integration, so this was a real gap, not just a redundant option.

All four `*_power` sensors are now `measurement`. Production Energy and Site Load Energy, which only ever accumulate, are now `total_increasing`. Net Energy and Battery Energy, which can move in either direction (net export/import, charge/discharge), are now `total` instead. Battery State of Charge is also now `measurement`, the same gap existed there but wasn't part of the original report. Since none of these ever had a `state_class` before, there's no existing statistics history to disrupt.

## [v2026.9.3] - 2026-09-16

### Bug Fix: Battery Reserve Percentage Shows Unknown When Not a 5% Step

**Contributor:** Special thanks to [@ratm](https://github.com/ratm) for the diagnosis, fix, and test coverage (PR #97)

The Battery Reserve Percentage select would show as unknown whenever the PVS reported a reserve that wasn't one of the fixed 5% steps (5%, 10%, 15%, and so on). The SunStrong app sets this with a continuous slider, so it's easy to land off that grid without meaning to, for example aiming for 40% and landing on 39%. Home Assistant blanks a select entity whenever its current value isn't in its declared list of options, so a perfectly real reading looked like no reading at all. A related rounding bug (int() truncating instead of rounding when converting the stored decimal to a percentage) could also shift a handful of specific values down by one percent, invisible on its own since none of the affected values landed on the 5% grid either.

The reserve percentage select now folds the device's actual value into its option list when it falls off the 5% grid, so it displays correctly and stays selectable, and uses proper rounding for the percentage conversion. On-grid reserves (the common case) see no change at all.

## [v2026.9.2] - 2026-09-15

### Bug Fix: Deprecated Device Registry Parameter (via_device)

Home Assistant 2026.9 started logging a deprecation warning for every inverter, meter, ESS, and PVS Live Data entity: "calls device_registry.async_get_or_create with a deprecated via_device parameter." This is how child devices (inverters, meters, batteries) link back to the parent PVS device in the device list. Home Assistant is replacing that mechanism with via_device_id ahead of removing via_device entirely in 2027.8. Updated all device linking to use the new parameter, no functional or visible change, this only affects internal device registry linkage.

**Minimum Home Assistant version raised to 2026.8.0.** The replacement API (via_device_id, async_get_device_id_by_identifier) didn't exist in Home Assistant before 2026.8.0. Without this floor, anyone on an older Home Assistant core would pass HACS's version check, update, and then crash on setup. Raised hacs.json accordingly, thanks to a sharp catch from a user in the community discussions.

### Bug Fix: Battery State of Health Showing 0% Instead of Unavailable

Some ESS/battery models don't report a State of Health value from the PVS at all. The integration defaulted a missing reading to 0, identical to a real 0% reading, so affected users saw a permanent, misleading "0% battery health" instead of the sensor correctly showing as unavailable. State of Charge and Customer State of Charge aren't affected, this was specific to State of Health. A missing reading now shows as unavailable instead of a fake 0%.

## [v2026.9.1] - 2026-09-03

### Enhanced SunPower Is Now an Official HACS Default Integration

This integration is now part of the official HACS default store. No more adding it as a custom repository, it's directly searchable and installable in HACS like any other listed integration. README installation instructions updated accordingly.

### Bug Fix: Reconfiguring Onto Old Firmware Silently Succeeded, Then Failed Later

Reconfiguring the integration to a new host IP (Settings, Devices & Services, Enhanced SunPower, Configure) never checked the detected firmware build against the minimum this integration supports, unlike the initial setup flow, which does. Pointing the integration at a PVS running old firmware would save without any warning, then only fail later with a generic "connection failed" notification during polling instead of a clear explanation. It now rejects old firmware at reconfigure time with the same message the initial setup flow already shows.

### Bug Fix: Setup Screen Never Actually Showed Its Own Error Details

Found while fixing the above: the initial setup screen's specific, already-written guidance for different failure types (old firmware, timeout, wrong IP, auth failure) was computed correctly every time, then silently discarded, because the screen's description text never actually referenced the placeholders holding that text. Every failure, regardless of cause, showed only a single generic "Failed to connect to PVS" message. The setup screen and the password step (which had the same issue with the detected firmware build) now show what was already being computed.

**What changes for you:** if a PVS connection fails during setup or reconfigure, you'll now see the specific reason and troubleshooting guidance instead of a generic message. No functional change if setup already succeeds for you.

---

## [v2026.8.7] - 2026-08-29

### Bug Fix: Battery Control Mode and Reserve Percentage Showing "Unknown"

Reported in [issue #90](https://github.com/smcneece/ha-esunpower/issues/90). The Battery Control Mode and Battery Reserve Percentage select entities would briefly show "Unknown" after changing either one, whether from Home Assistant or the SunStrong app, for up to one full polling interval.

The cause: battery control mode and reserve percentage are only fetched from the PVS during an actual poll. The integration checks the cache's timestamp before polling and reuses it instead of polling again if a real poll already happened recently enough, a protection originally added to stop rapid Home Assistant restarts during development from hammering the PVS with a fresh poll every time. Normal scheduled polling always does a real poll regardless of interval length, since by the time the next scheduled tick arrives the cache is already about as old as the interval itself; this protection instead kicks in for refreshes that land sooner than that, which is exactly what happens right after changing either select entity, since they explicitly ask for an immediate refresh, moments after a real poll most likely just ran. That reused-cache path never carried battery configuration forward at all, so it vanished entirely instead of continuing to show the pre-change value, reappearing only once the next real scheduled poll landed. The same gap could also make the ESS Configured Mode sensor go blank, and a separate, related gap could do the same on an ordinary poll if the battery-config portion of that poll failed to reach the PVS while the rest of the poll succeeded. All three now hold their last known value instead of disappearing.

**What changes for you:** Battery Control Mode, Battery Reserve Percentage, and ESS Configured Mode should no longer flash "Unknown" between changes.

---

## [v2026.8.6] - 2026-08-29

### Security Hardening: Virtual Production Meter's Device and Entity Names

A follow-up review found the PVS serial still appearing unmasked, this time on the virtual production meter (the aggregated meter created from your inverters when you don't have a physical power meter). Its `DESCR` field, used as both the device card name and substituted into every one of its entity titles, was built directly from the meter's internal identifier, which embeds the full PVS serial. Since descriptive names are on by default, this was live for every install with inverters and no physical meter: the device card and entities read things like "Virtual Production Meter ZT222885000549*****pv" with the password portion unmasked. Now masked at the source, same as everywhere else.

**What changes for you:** if you have a virtual production meter, its device name and entity names will show a masked serial after this update. Display-only change, no entities renamed or lose history.

### Bug Fix: Options Dialog Would Crash on Home Assistant 2024.11

`SunPowerOptionsFlowHandler` relies on Home Assistant auto-populating `self.config_entry`, which only started in Home Assistant 2024.12, one release later than `hacs.json` previously declared. On 2024.11.x the integration would install and poll normally, but opening Configure would raise an error before the dialog rendered. Minimum supported Home Assistant version is now correctly 2024.12.0.

### Cleanup: Removed Unused simplejson Dependency

A startup diagnostic log line imported `simplejson` solely to print its version number; nothing in the integration actually uses it for JSON handling (that's all done with the standard library). Removed the dependency and the diagnostic line, so installing this integration no longer pulls in a package it never used.

### Internal: Added a Regression Test for This Class of Bug

Added an automated test (`tests/test_data_processor.py`) that walks every device record `convert_sunpower_data()` produces and fails if the PVS's password (the serial's last 5 characters) appears anywhere except the internal `SERIAL` identifier field. This exact class of bug has now shipped twice; this makes it fail a test run instead of depending on manual review catching it a third time.

### Cleanup: Invalid hacs.json Country Field

`hacs.json` declared `"country": ["ALL"]`, which isn't a real value in HACS's schema, only actual ISO 3166-1 country codes are valid there, and the field should simply be omitted entirely for a worldwide integration. Removed.

---

## [v2026.08.5] - 2026-08-27

### Security Hardening: PVS Serial Removed from Sensor Names, Device Names, and Setup Dialog

A follow-up review found the PVS serial appearing in several user-visible places, not just logs. Since its last 5 characters are the varserver authentication password, none of these were safe to leave as-is:

- All 14 PVS diagnostic sensors and the PVS binary sensor include the PVS serial in their entity name when descriptive names are enabled. This affects every install, not just multi-PVS households. The serial is now masked in these names (for example `PV Supervisor PVS6 ZT222885000549*****`).
- The PVS device card itself (Settings, Devices & Services, Enhanced SunPower, the PVS device) falls back to showing `{model} {serial}` as its name whenever the PVS's raw data doesn't include a description field, which is always, for every install. This is now masked the same way.
- The "PVS Live Data" virtual device (created when WebSocket live data is enabled) used the bare last 5 characters of the serial, the password itself, as its device name suffix. That suffix is now gone entirely; the device is just named "PVS Live Data". In a multi-PVS household this name is no longer unique per PVS, but the device still links to the correct physical PVS (which does have a distinguishing name), so nothing is actually ambiguous.
- The password setup screen (step 2 of initial setup) displayed the full serial number directly above the password entry field, as reference text. Setup screens are exactly what people screenshot into support requests. It's now masked there too.
- Two data-validation error paths that could include the PVS serial in an error message (visible in logs and in a "data conversion failed" error) are now masked, and a separate malformed-data warning that could dump a raw device record no longer prints record contents at all, only field names.

**What changes for you:** if you use descriptive names, your 14 PVS diagnostic sensor names and the PVS device card name will show a masked serial after this update. This is a display-only change, no entities are renamed or lose history, since only the human-readable name changed, not any entity ID. If you have live data enabled, the "PVS Live Data" device no longer has a name suffix at all, same reasoning, no entities affected.

### Improvement: Integration Icon Now Also Ships In-Tree

Home Assistant 2026.3 added support for integrations shipping their own icon/logo directly in a `brand/` folder, which takes priority over the community brands repository when present. This integration's icon was already working via the brands repository (`sunpower` has been an official Home Assistant brand since before SunPower's bankruptcy), so this isn't fixing broken icons, it's just adding the newer, more resilient option alongside the existing one. Added `custom_components/sunpower/brand/` with the same icon and logo images already published for this domain.

### Bug Fixes: Options Dialog Crash, Options Not Applying, Polling Switch Reset, and More

An independent code review of the full codebase (unrelated to the HACS security review above) turned up several functional bugs:

- **Options dialog could crash on Submit.** If you selected an email notification service but left the recipient blank, submitting the options form raised an error instead of showing the validation message, due to a misplaced indentation level in the code. Fixed.
- **Submitting the options dialog silently re-enabled polling if it had been turned off.** The Polling Enabled switch's state lives in the same storage the options dialog rewrites, and the options dialog wasn't preserving it, so visiting Configure after turning polling off would turn it back on with no indication anything changed. Fixed.
- **Live data sensors could be permanently skipped if the PVS was offline at Home Assistant startup.** If the PVS wasn't reachable when Home Assistant started, WebSocket live data sensors were never created, even after the PVS came back online, until another full restart. They're now created via the same recovery path regular sensors already use.
- **Flash memory critical alert never actually fired.** The alert crashed internally due to a formatting mismatch (passing an already-formatted percentage string through a numeric format specifier), silently swallowed as a harmless-looking debug log line. The alert now sends correctly.
- **Diagnostics download reported some settings incorrectly.** The diagnostics export used the wrong internal names for the flash memory threshold and debug notifications settings, so it always showed them as unconfigured regardless of your actual settings, and included two settings left over from a removed feature. Fixed and cleaned up.
- **WebSocket reconnects could briefly blank live data sensors.** A brief gap between a WebSocket reconnect and the next real data arriving could show live data sensors as "Unknown" instead of holding their last known value, which was the intended behavior through outages. Fixed.
- **Virtual production meter's frequency and voltage sensors could show implausible readings during sunrise/sunset.** These are averaged across all inverters; inverters that are cached because they're temporarily offline contribute a placeholder zero for these two fields, which was pulling the average toward zero while some panels were still waking up. They're now excluded from the average (their power/energy contribution, which is summed rather than averaged, was never affected).
- **A partial poll during sunrise/sunset could transiently understate the virtual production meter's Lifetime Power.** The disk cache's inverter-preservation logic only kicked in when a poll returned zero inverters, not when it returned some but not all of them, which is the more common case during sunrise/sunset. It now preserves any inverters missing from a given poll individually, matching the equivalent logic already used elsewhere.

---

## [Unreleased] - v2026.08.4

### Security Hardening: Two Remaining Debug Log Lines Closed

The last two DEBUG-level log lines still carrying the unmasked PVS serial are now fixed, in the exception-handling branches of the same flash memory and flash wear checks fixed in v2026.08.3. They only fire when the PVS reports a value that fails to parse as a number, an edge case, but the fix is the same one-line masking applied everywhere else.

### Bug Fix: Options Dialog Could Crash on Older Home Assistant Versions

`hacs.json` declared support back to Home Assistant 2024.6.0, but the integration options dialog relies on `self.config_entry` being automatically available, which Home Assistant only started doing in 2024.11. Opening integration options on a 2024.6 through 2024.10 install would have raised an error. The minimum supported Home Assistant version is now correctly set to 2024.11.0.

### Cleanup: Removed Unreachable SunStrong Migration Code

`converter.py`, a file for migrating entities away from a separate competing integration, was never actually called from anywhere in the codebase. While auditing it we found it had the same unmasked PVS serial logging as everything else fixed this week, in three places, but since the code path was completely unreachable it could never have actually run. Removed entirely rather than patched, since it served no active purpose.

---

## [Unreleased] - v2026.08.3

### Security Hardening: Remaining PVS Serial Exposure Closed

A follow-up review found the PVS serial still reaching the log, and in one case a permanent device identifier, in a few places the earlier pass missed:

- The virtual production meter's serial (built from the full PVS serial) was logged at INFO on every single poll cycle. Now masked.
- The flash memory and flash wear WARNING log lines still logged the raw serial, even though the paired mobile notification text right next to them was already masked. Now masked.
- The polling enabled/disabled notification (shown when toggling the `switch.polling_enabled` entity) still showed the full serial in its message text and used it in the notification's internal ID. The message is now masked, and the ID no longer uses the serial at all.
- A multi-PVS-only code path used the raw password itself (not just the derived serial) to build an identifier for the second PVS's diagnostics device, so the password became a permanent part of that device's entity IDs, not just a log line. It now uses Home Assistant's own internal entry ID instead, which is not derived from anything sensitive.

**Note for multi-PVS households only** (running more than one separate PVS gateway under one Home Assistant instance): the second-and-later PVS's "Enhanced SunPower Diagnostics" device (poll success rate, response time, etc.) will appear as a new device after this update, since its identifier changed. The old one will stop updating. Try deleting it via the three-dot menu on the device card; if Home Assistant does not allow it while the integration is active, remove and re-add the integration and it will clear along with it. This does not affect the actual PVS, inverter, or power meter entities, and does not affect single-PVS installs at all.

---

## [Unreleased] - v2026.08.2

### Security Hardening: PVS Serial Number No Longer Logged or Included Unredacted

Following the v2026.08.1 password logging fix, a broader review found the same underlying value, the PVS serial number, still appearing in several other places. The last 5 characters of the PVS serial are the varserver authentication password, so logging or exporting the full serial is equivalent to exposing the password, even when the log line does not say "password."

The full PVS serial is no longer written to the Home Assistant log. Around a dozen log lines across setup, startup, and entity creation now show a masked version (for example `ZT222885000549*****`) so the device can still be identified for troubleshooting without exposing the password portion.

The flash memory and flash wear critical alerts also embedded the full serial in the alert text. Since these alerts can be pushed to a mobile device, this was the one path where the value could leave the local network entirely. Both alerts now use the masked serial as well.

Diagnostics downloads (Settings, Devices & Services, Enhanced SunPower, three-dot menu, Download Diagnostics) previously included the full PVS and inverter serial numbers and the PVS's LAN IP address with no redaction, inside the raw PVS data sample and the device summary. Since diagnostics files are the standard thing to attach to a GitHub issue or support request, this was the most likely real-world exposure path. Diagnostics output is now redacted using Home Assistant's standard redaction helper before it is generated, including a device description field that repeated the same serial number as plain text under a different name.

No functional change: setup, authentication, notifications, and diagnostics all work exactly as before, only the exposed values changed.

### Security Hardening: Password Field Now Masked, Diagnostics No Longer Report Mobile Device Name

The PVS password field (last 5 characters of the serial) was a plain text input during setup and in integration options, so it displayed in cleartext whenever the form was open. It now uses Home Assistant's standard masked password field with a show/hide toggle, matching how every other credential field in HA behaves.

Diagnostics downloads also reported the exact name of your configured mobile notification device (for example `mobile_app_johns_iphone`), which can reveal a device owner's name or phone model in a file meant to be shared for troubleshooting. Diagnostics now report only whether a mobile device is configured, not which one.

Separately, diagnostics previously reported "password configured" by checking a config key that was never actually used, so it always showed as not configured regardless of setup. It now checks the correct key.

### Cleanup: Removed Leftover Legacy Files, Fixed Deployment Script to Prevent Recurrence

Three files from the old firmware and pypvs removal work (`sunpower.py`, `varserver.py`, `pypvs_converter.py`) were still shipping in releases despite being retired months ago. They were not imported or used anywhere, dead weight rather than a functional issue, but removed for a cleaner codebase.

The deployment script only ever copied files into the release, it never removed files that had been deleted from the source, so removed files could keep shipping indefinitely without anyone noticing. It now removes stale files during packaging so this can't happen again.

---

## [Unreleased] - v2026.08.1

### Security Fix: PVS Password Written to Home Assistant Log

The PVS password (last 5 characters of the serial number) was being written to the Home Assistant log at INFO level during setup and on every integration start, including a partial value and its length. Since these log lines run during normal operation, not just when debug logging is enabled, the password was visible in the log by default.

The password is no longer logged anywhere, in full or in part. Setup and authentication continue to work exactly as before, only the log output changed.

If you have log files containing lines like `Setup: Password=` or `Auth details: host=... password=...`, treat the value as exposed and consider it when sharing logs for troubleshooting.

### Bug Fix: Ghost Inverter Device Created from Malformed PVS Record

In rare circumstances the PVS can return a device record with no serial number or "n/a" as the serial. Previously these records passed through and created a ghost device in Home Assistant (visible as "Inverter n/a" in the integration device list) and triggered a false "New Inverters Detected" notification.

Serial numbers are now validated before device creation. Any record with an empty or "n/a" serial is rejected and a WARNING is logged at default log level so it is visible without enabling debug logging. The fix applies to inverters, power meters, ESS devices, and transfer switches.

If you have an "Inverter n/a" device from a previous install, delete it via the three-dot menu on the device card. If HA does not allow deletion, remove and re-add the integration; your history is preserved.

---

## [Unreleased] - v2026.06.1

### Bug Fix: Battery SOC Sensors Missing Device Class

All battery state of charge and state of health sensors were missing the `battery` device class. This caused them to be excluded from the HA 2026.6 Energy Dashboard battery state of charge sensor picker, and may have affected other HA features that filter on device class.

Root cause: ESS sensor definitions existed in two places. The core definitions had device class set correctly but are overridden by battery-specific definitions when a battery system is present. The battery-specific definitions were missing device class entirely. The now-unreachable duplicate core definitions have also been removed.

Affected sensors: ESS Customer State of Charge, ESS State of Charge, ESS State of Health, Battery Customer State of Charge, Battery System State of Charge, SunVault Customer State of Charge, SunVault System State of Charge.

---

## [Unreleased] - v2026.05.7

### Bug Fix: Outlier Protection Scoped to Energy Sensors

The outlier protection added in v2026.05.6 was incorrectly triggering on the PVS uptime sensor after a reboot. Uptime legitimately resets to zero on reboot, but the check was holding the pre-reboot value and logging warnings. Outlier protection is now scoped to energy sensors only (`SensorDeviceClass.ENERGY`), so uptime and other non-energy sensors that can legitimately reset are handled correctly.

### Documentation: README Reorganized

Energy Dashboard setup moved near the top of the README. Several long sections trimmed or removed. Battery system Energy Dashboard sensor guidance added.

---

## [Unreleased] - v2026.05.6

### Improvement: Indefinite Hold-Last-Value for Live Data Sensors

Live data sensors now hold their last known value indefinitely through WebSocket disconnects rather than expiring after 150 seconds. Sensors show their last value through PVS reconnects, HA restarts, and brief outages. The only time a live data sensor goes unavailable is before the very first value is received after install.

This also reflects a better understanding of the PVS session cycle: the auth session expires at roughly 8 minutes, at which point the WebSocket silently stops sending and the auth cookie becomes invalid. The integration handles full re-authentication automatically. With indefinite hold, the roughly 90-second reconnect gap is completely invisible.

### Improvement: Polled Sensor Hold-Last-Value and Outlier Protection

All regular polled sensors (inverters, power meters, PVS) now hold their last known value when the coordinator cannot reach the PVS, rather than going unavailable. Sensors only go unavailable before the first value is ever received after install.

Lifetime energy sensors (`TOTAL_INCREASING` state class) also have outlier detection: if a poll returns a value less than 10% of the last known value, the integration holds the previous value and logs a warning instead of passing the anomalous reading through. This prevents the PVS briefly reporting 0 for an inverter's lifetime energy counter from corrupting utility meter accumulations and HA statistics.

### New: Live Data Write Interval Control

A configurable write interval is now available for WebSocket live data power sensors (production, net power, site load, battery power). The setting controls how often sensor values are written to Home Assistant state and the recorder database.

The interval can be set in two places:
- Integration options (Live Data page): 1-60 seconds, default 1 second
- New `number.live_data_write_interval` entity on the PVS device (Config category): same range, controllable from automations and the HA UI without entering integration settings

Default is 1 second for full 1-per-second WebSocket resolution. Increase to reduce recorder database growth if you have many live data sensors enabled.

---

## [v2026.05.5] - 2026-05-19

### Bug Fix: Live Data Sensors Showing Unavailable Every 10 Minutes

The PVS firmware closes the WebSocket connection every 10 minutes as a hard session limit, reconnecting within 2-6 seconds. Each cycle was recording a brief unavailable state in the history graph.

Live data sensors now hold their last known value for up to 150 seconds during a disconnect. The 10-minute firmware reconnect cycles are invisible in the history graph. PVS reboots (8-10 minutes) still appear as unavailable after the 150-second hold expires.

---

## [Unreleased] - v2026.05.4

### Bug Fix: Spurious WebSocket Reconnects at Stable Peak Production

The stale connection timeout introduced in v2026.05.3 was set too aggressively at 60 seconds. At stable peak production the PVS naturally sends WebSocket messages less frequently, with quiet periods of 60-70 seconds between notifications when power output is not changing. The 60-second timeout was firing during these normal quiet periods, causing unnecessary reconnects and brief unavailable states every minute or so.

Adjusted to 90 seconds, which sits between the normal quiet period (60-70 seconds) and a genuinely stale connection (150+ seconds of silence).

---

## [Unreleased] - v2026.05.3

### Bug Fix: Live Data Power Sensors Showing Spikes

Users with WebSocket live data enabled were seeing a jagged, spiky pattern on production power, site load, net power, and battery power sensors in the history graph. During active production the PVS WebSocket sends power readings every 1-2 seconds. Each update was being written directly to Home Assistant state, so rapid power fluctuations were captured at full resolution and appeared as spikes in the history graph.

Power sensors now use a 10-second minimum write interval. The sensor tracks every WebSocket update internally but only pushes a new value to Home Assistant state at most once every 10 seconds, smoothing the history graph while keeping the sensor responsive.

### Bug Fix: Live Data Power Sensors Showing Flat Lines

The PVS periodically stops sending WebSocket messages for an extended period while keeping the TCP connection open. The sensor holds its last value during the silence, creating flat segments in the history graph lasting 2-3 minutes. When stale detection reconnected, the seeded value jumped to the current production level, creating a visible step.

The stale detection timeout has been reduced from 180 seconds to 90 seconds. Flat segments are now limited to roughly 1.5 minutes in the worst case.

### Maintenance: Stale Entity Cleanup

Users upgrading from older versions may see a Hardware Version entity and an Update entity under the PV Supervisor device both showing Unavailable. These are leftovers from the original integration. Hardware revision is now shown in the device info card; the firmware update endpoint no longer exists on new firmware. Both entities can be safely deleted via Settings, Devices & Services, Entities.

---

## [Unreleased] - v2026.05.2

### Breaking Change: Old Firmware Support Removed

Old firmware (dl_cgi, BUILD below 61840 on PVS6 or below 5408 on PVS5) is no longer supported. The integration now requires new firmware (varserver) exclusively. This removes approximately 1,400 lines of old firmware code including the entire dl_cgi client, legacy health checks, and old firmware configuration branches.

**If you are on old firmware:** v2026.05.1 is the last version that supports it. See [Old Firmware Install Guide](old_firmware_install.md) for pinning instructions before updating.

Files removed: `sunpower.py` (legacy dl_cgi HTTP client), `varserver.py` (unused legacy file).
Files simplified: `__init__.py`, `config_flow.py`, `health_check.py` (major old firmware branch removal).

### New: Polling Interval Control Entity

A new `number.polling_interval` entity is now available under the PVS device (Config category). This lets you control the polling interval from automations or the HA UI without going into integration settings. The entity enforces the same minimum as the config flow (10s standard, 20s battery systems) and updates the coordinator immediately.

### Improvement: Hardware Revision in Device Info Card

Hardware revision (`HWVER`) is now shown as a separate field in the device info card rather than combined with the firmware version string. Both firmware version (`sw_version`) and hardware revision (`hw_version`) are now properly mapped to the corresponding Home Assistant device info fields.

### Bug Fix: Live Data Sensors Show Unknown After WebSocket Reconnect

When the WebSocket reconnects (after a PVS nightly reboot or HA restart), live data sensors now immediately show real values instead of unknown/null.

Previously `PVSLiveData` was initialized with all fields as `None` on connect and sensors stayed unknown until the PVS broadcast a change. At night with zero production and stable site load the PVS may not broadcast for an extended period, leaving sensors stuck in an unknown state indefinitely.

Fix: on WebSocket connect the coordinator immediately polls varserver for `/sys/livedata/*` current values and seeds the live data object before the first WebSocket message arrives.

### Change: Status Notifications Now Disabled by Default

General status notifications default to off for new installs. Several users reported the previous default as noisy, particularly at faster polling intervals. The setting can be re-enabled in integration options.

Existing installs are not affected; this only changes the default presented during initial setup.

### Improvement: Clear Error for Old Firmware Users

Attempting to set up the integration on old firmware now shows a specific error message with the detected BUILD number and a link to the Old Firmware Install Guide, rather than a generic connection failure.

---

## [Unreleased] - v2026.04.7

### Bug Fix: WebSocket Live Data Option Incorrectly Shown to PVS5 Users

- `config_flow.py`: The Live Data configuration step was offered to all new firmware users including PVS5. The PVS5 firmware does not implement the WebSocket telemetry feature (`/sys/telemetryws/enable` returns 400 and port 9002 does not open on PVS5). The option is now gated on PVS6 hardware specifically (firmware build >= 61840). PVS5 users on new firmware will skip the Live Data step and go directly to Notifications during options configuration.

### Bug Fix: Flash Wear Sensor Clamped at 100% and Defaults to Unavailable When Unread

- `varserver_client.py`: Flash wear percentage now caps at 100% using `min(100, ...)`. eMMC "extended lifetime" values (e.g. 0x0B) would previously produce readings above 100%.
- When the `/sys/pvs/flashwear_type_b` variable cannot be read (PVS5 may not expose it, or a fetch error occurs), the sensor now shows as unavailable instead of 0%. Zero was misleading as it implied 0% wear rather than "unknown."

---

## [Unreleased] - v2026.04.6

### Improvement: WebSocket Stale Detection Tuning

- Increased stale timeout from 90s to 180s. During stable conditions (steady production, constant load) the PVS WebSocket may not send messages for extended periods since it only broadcasts on value changes. The 90s threshold was triggering unnecessary reconnects on stable systems.
- Downgraded the stale timeout log message from WARNING to INFO and clarified that it is self-recovering ("closing and reconnecting").

### Notice: Old Firmware Support Being Removed in Next Release

Support for old firmware (dl_cgi, BUILD below 61840 on PVS6 or below 5408 on PVS5) will be removed in the next release. This is the last version to support it. Old firmware users on HACS should switch to a manual install of this version before the next update. See README for full instructions.

### Bug Fix: Standalone aiohttp Sessions Created Where Shared Session Should Be Used

- `config_flow.py`: Firmware detection function (`get_supervisor_info`) was creating its own `aiohttp.ClientSession` for the supervisor/info probe at setup time. Now uses the shared HA session passed from the config flow.
- `sunpower.py` (old firmware): `_get_ess_data_legacy` was creating a new `aiohttp.ClientSession` on every ESS poll call. Now reuses the class-level session managed by `_ensure_session()`, consistent with how the rest of the class handles HTTP.

### Bug Fix: Shared HA Session Cookie Jar Being Cleared on Every Poll

- `varserver_client.py` was calling `session.cookie_jar.clear()` before each varserver POST request. The session is the shared aiohttp session provided by Home Assistant, so this call was clearing cookies for all integrations on the system, not just ours. The clear was also unnecessary since cookies are passed explicitly in each request. Removed both occurrences (initial request and re-auth retry path).

### Improvement: Reduced Log Spam During PVS Offline Periods

- Polling errors during PVS reboots or connectivity loss now log at WARNING on the first failure, then drop to DEBUG for subsequent failures. Previously every failed poll logged at ERROR, producing hundreds of log entries during a nightly PVS reboot.
- A single INFO recovery message is logged when the PVS comes back online, making it easy to see when connectivity restored.

---

## [Unreleased] - v2026.04.5

### Bug Fix: Diagnostics Device Showing Wrong Version

- Enhanced SunPower Diagnostics device was displaying a hardcoded firmware version string ("2025.8.12") instead of the actual installed integration version. Fixed by reading version from manifest.json at load time.

### Improvement: Live Data Sensors No Longer Build Long-Term Statistics

- All live data sensors had `state_class` set, causing HA to build long-term statistics for them despite the Energy Dashboard not using them. Removed `state_class` from all live data sensors to reduce recorder overhead. Display and dashboard behavior is unchanged.
- Added TROUBLESHOOTING.md section with `recorder.exclude` config for users who want zero database writes from live data sensors (useful for SD card installs or display-only use).

---

## [v2026.04.4] - 04-2026

### New Feature: WebSocket Live Data (New Firmware Only)

**Real-time sensor updates via PVS WebSocket on port 9002**
- New "PVS Live Data {serial}" virtual device created when live data is enabled
- 12 sensors covering production, net grid, site load, battery (battery-only sensors created only when battery system detected)
- Sensors update when values change, not on poll schedule
- Power sensors threshold-filtered (default 0.05 kW) to reduce database writes during stable conditions
- WebSocket auto-reconnects with exponential backoff if connection drops
- Enabled via integration options > Live Data page (new firmware only; does not appear for old firmware)
- Data Timestamp sensor included but disabled by default

> ⚠️ SD Card Warning: Real-time updates generate significantly more database writes than polling. SSD storage recommended.

**Files added:** `livedata.py`, `pvs_websocket.py`

**Files modified:** `__init__.py`, `sensor.py`, `config_flow.py`, `const.py`, `varserver_client.py`, `translations/en.json`

### Log Level Cleanup: PVS Reboot / Connection Loss

**Reduced log noise during PVS reboots and connectivity loss**
- `pvs_websocket.py`: WebSocket connection failures during reconnect attempts downgraded from ERROR to WARNING. WebSocket heartbeat/PONG errors downgraded from WARNING to DEBUG.
- `varserver_client.py`: Varserver POST connection errors downgraded from ERROR to WARNING.

These errors are expected and self-recovering during a PVS reboot. They will now appear as WARNING instead of ERROR in the HA log.

---

## [v2026.04.3] - 04-2026

### Bug Fix: "Reserve" Battery Mode Incorrectly Mapped

**Fixed: Battery Control Mode dropdown shows "unknown" when battery is in Reserve mode**
- **Problem**: In v2026.04.1, the "Reserve" option in Battery Control Mode was incorrectly mapped to the varserver value `TARIFF_OPTIMIZER`. The correct varserver value for Reserve is `BACKUP_ONLY`. This meant selecting "Reserve" from the dropdown was writing the wrong value to the PVS, and a battery already in `BACKUP_ONLY` mode would show as "unknown" in the dropdown.
- **Fix**: Corrected the mapping so "Reserve" writes and reads `BACKUP_ONLY`. `TARIFF_OPTIMIZER` is a firmware-internal holding state only, not a user-selectable mode.
- **Note**: This is a second breaking change to battery automations in quick succession. Any automation using `option: "Reserve"` from v2026.04.1 was already writing the wrong value. After upgrading to v2026.04.3, the "Reserve" option will work correctly.

**Files Modified:**
- `select.py`: Fixed `BATTERY_MODE_MAP` - "Reserve" now maps to `BACKUP_ONLY` instead of `TARIFF_OPTIMIZER`

---

## [v2026.04.2] - 04-2026

### Bug Fix: Startup Crash on Some PVS Firmware Versions

**Fixed: Integration fails to load when PVS does not expose `/sys/pvs/flashwear_type_b`**
- **Problem**: Some PVS firmware versions do not have the `flashwear_type_b` varserver variable. Rather than returning a "no data" response, the PVS hangs on the request indefinitely. The integration had no per-request timeout, so it waited forever until Home Assistant's bootstrap stage 2 timeout cancelled the entire setup. `asyncio.CancelledError` is a `BaseException` (not `Exception`), so the existing `except Exception` block did not catch it, and the cancellation propagated up crashing the integration load.
- **Fix**: Added a 15-second `aiohttp.ClientTimeout` to every varserver POST and auth GET request. A non-responsive PVS variable now fails cleanly after 15 seconds rather than hanging indefinitely.

**Files Modified:**
- `varserver_client.py`: Added `aiohttp.ClientTimeout(total=15)` to all HTTP requests; added explicit `asyncio.TimeoutError` handler in `_post_vars`

---

## [v2026.04.1] - 04-2026

### Battery Mode Investigation: Two New Sensors + Control Mode Fix (Needs Verification)

**Context**: User reports revealed that the PVS varserver has two separate battery mode fields: `opMode` (real-time operational state) and `control_mode` (user-configured mode). The battery firmware automatically switches `opMode` to TARIFF_OPTIMIZER at SOC limits (reserve floor and 100% charge) as a normal limit-protection behavior. Previously the integration was reading `opMode` and using it for the Battery Control Mode select entity, which may have been incorrect.

**Changes:**
- **Battery Control Mode select**: Now reads `control_mode` from the varserver config path `/ess/config/dcm/mode_param/control_mode` directly, rather than using `opMode` from ESS telemetry. Per API documentation these are separate fields. Whether they differ in practice is unconfirmed pending user testing with actual hardware.
- **New sensor: ESS Configured Mode**: Read-only sensor showing the polled `control_mode` value. Compare this against ESS Operating Mode to see if they differ.
- **New sensor: ESS Operating Mode**: Previously defined but hidden (diagnostic category). Now visible by default. Shows real-time `opMode` from ESS telemetry.

**Goal**: With both sensors visible, users with SunVault systems can report whether `control_mode` and `opMode` ever differ, which will confirm whether the original code was wrong or intentional.

**Battery Mode Labels Updated to Match SunStrong App**
- User reports confirmed the varserver mode `TARIFF_OPTIMIZER` corresponds to the SunStrong "Reserve" mode, not a user-selectable "Tariff Optimizer" option. SunStrong only exposes three modes: Self Supply, Cost Savings, and Reserve.
- Renamed "Tariff Optimizer" to "Reserve" in the Battery Control Mode select entity.
- Removed "Emergency Reserve" (BACKUP_ONLY) as it does not appear to be a real user-facing mode in any known firmware version.
- **Breaking change**: Any HA automations using `option: "Tariff Optimizer"` or `option: "Emergency Reserve"` must be updated to `option: "Reserve"`.

**Auth Failure Log Level**
- Changed varserver auth failure log messages from ERROR to WARNING since the coordinator retries automatically. Reduces alarming red entries in HA logs during transient connectivity issues at startup.

**Bug Fix: False Firmware-Upgrade Notification**
- When the PVS varserver temporarily omits the firmware version from its response (which can happen during nightly PVS operations such as cloud sync or internal service restarts), the integration was defaulting the missing value to the string `"Unknown"` instead of blank. The firmware change detector then saw `"2025.10.20.61846" -> "Unknown"` as a real upgrade and sent a notification. Since `"Unknown"` is a non-empty string, the guard that was supposed to suppress empty values had no effect. Fixed by defaulting the missing value to an empty string so the guard works correctly and no false notification fires.

**Files Modified:**
- `__init__.py`: Battery config polls `control_mode` from varserver config path; stores value in ESS device dicts for sensor exposure
- `battery_handler.py`: Added `ESS_CONFIGURED_MODE` sensor; `ESS_OP_MODE` moved out of diagnostic category
- `select.py`: Mode labels updated to match SunStrong app; BACKUP_ONLY removed
- `varserver_client.py`: Auth failure log level changed from ERROR to WARNING; SWVER default changed from `"Unknown"` to `""` to prevent false firmware-upgrade notifications

---

## [v2026.03.5] - 03-2026

### Bug Fix: Memory Leak Crash for IP-Serial PVS Devices

**Fixed: Home Assistant crashes after ~31 hours when PVS serial is an IP address**
- **Problem**: When a PVS reports an IP address as its serial number, `generate_safe_virtual_serial()` used `int(time.time())` as a suffix, creating a brand-new HA entity on every poll cycle. Over time the entity registry, device registry, and statistics database grew without bound. One affected user accumulated 7,839 phantom devices, 62,704 phantom entities, and 6.3 GB of RAM usage before Home Assistant crashed with a segmentation fault.
- **Fix**: Replaced `int(time.time())` with a fixed `_virtual` suffix. The virtual meter serial is now `virtual_production_meter_meter_virtual`, stable across restarts and poll cycles.
- **Recovery**: Users who hit this bug will have orphaned timestamp-named entities remaining after the update. These can be removed via the HA entity registry UI or by stopping HA and cleaning the registry manually.

**Files Modified:**
- `data_processor.py`: `generate_safe_virtual_serial()` uses a fixed `_virtual` suffix

**Contributor:** [@joshchiou](https://github.com/joshchiou) - PR #64

---

## [v2026.03.4] - 03-2026

### Bug Fix: PVS5 Setup Failure

**Fixed: PVS5 systems could not be added to Home Assistant**
- **Problem**: PVS5 firmware does not include a standalone `BUILD` field in the supervisor/info response. The build number is embedded in the `SWVER` string (e.g. `"2025.11, Build 5408"`). The integration looked only for a standalone `BUILD` field, found nothing, and fell back to legacy dl_cgi mode which returned a 403 error since PVS5 new firmware requires authentication. Setup failed entirely.
- **Fix 1**: `get_supervisor_info()` now falls back to parsing the `SWVER` field when no standalone `BUILD` field is present. The existing `parse_build_number()` function already handled this format; it just was not being called with SWVER as input.
- **Fix 2**: PVS5 is now correctly identified as new firmware (varserver) regardless of build number. The 61840 build threshold only applies to PVS6 hardware. Any PVS5 with a detected build number is treated as new firmware.
- **Fix 3**: The 60-second polling minimum for old firmware no longer applies to PVS5, which uses new firmware and should follow the 10-second minimum.

**Files Modified:**
- `config_flow.py`: `get_supervisor_info()` falls back to SWVER for BUILD, returns model; `_validate_pvs()` and options flow treat PVS5 as new firmware; `_adjust_polling_for_old_firmware()` skips enforcement when `uses_pypvs` is True

---

## [v2026.03.3] - 03-2026

### Bug Fix: Virtual Production Meter Sunrise Spike

**Fixed: Virtual production meter reporting incorrect lifetime value at sunrise**
- **Problem**: At sunrise, PVS inverters do not all come online simultaneously; they report in to the PVS one by one over several poll cycles. The virtual production meter aggregates lifetime kWh from all inverters, so early morning polls produced a partial sum much lower than the actual lifetime total. When the last inverters came online, the meter appeared to jump by tens of thousands of kWh
- **Impact**: Any utility meter helper using the virtual production meter as its source would record this jump as a massive daily production spike, corrupting daily statistics and requiring manual SQLite cleanup to fix
- **Fix**: The integration now fills in any missing inverters from cache on every poll (not just when all inverters are absent). Missing inverters contribute their last known lifetime kWh while their real-time power values are zeroed. As each inverter comes online, its fresh data replaces the cached value. The virtual meter sum remains stable through the entire sunrise startup sequence

**Files Modified:**
- `__init__.py`: Extended cache merge logic to restore individual missing inverters on every poll, not only when all inverters are absent

---

## [v2026.03.2] - 03-2026

### Bug Fix: Battery Control Improvements

**Fixed: TARIFF_OPTIMIZER mode displaying as blank**
- Some battery systems use a `TARIFF_OPTIMIZER` operating mode not previously in the integration mode list, causing the Battery Control Mode dropdown to show blank
- Added "Tariff Optimizer" as a selectable mode

**Fixed: Reserve percentage dropdown missing values**
- Battery Reserve Percentage dropdown previously only offered 10%% increments; values like 25%% caused the dropdown to show blank
- Expanded to 5%% increments from 5%% through 100%%

**Files Modified:**
- `select.py`: Added TARIFF_OPTIMIZER to BATTERY_MODE_MAP; expanded RESERVE_PERCENTAGE_OPTIONS to 5%% increments

---

## [v2026.03.1] - 03-2026

### Bug Fix & Technical Improvement: Removed pypvs Dependency

**Fixed: Inverters disappear after nighttime Home Assistant restart**
- **Problem**: If HA restarted while inverters were offline (nighttime), they would never populate in the morning - requiring a second manual restart during daylight to recover
- **Root Cause**: The `pypvs` library `probe()` function runs once at startup, finds no inverters (offline at night), sets a permanent flag, and never re-checks. Issue filed with pypvs project in January 2026 with no response in 6+ weeks
- **Fix**: Replaced pypvs with a direct implementation of the PVS varserver HTTP API (`varserver_client.py`). The new client queries all device types on every poll cycle and handles empty responses gracefully. Inverters populate automatically at sunrise regardless of when HA last restarted

**Removed: pypvs external dependency**
- Integration no longer requires the `pypvs` library - eliminates abandoned third-party dependency
- New `varserver_client.py` implements the varserver HTTP API directly (~380 lines): authenticate, query devices, return data in the same legacy format the rest of the integration already uses
- All sensor data, battery controls, and entity names are unchanged

**Files Modified:**
- `varserver_client.py`: New file - direct varserver HTTP client
- `__init__.py`: Replaced pypvs PVS object with VarserverClient
- `select.py`: Updated battery control to use VarserverClient
- `config_flow.py`: Replaced pypvs validation with VarserverClient authentication
- `manifest.json`: Removed `pypvs>=0.2.7` requirement
- `pypvs_converter.py`: Deleted - conversion now done inside VarserverClient

---

## [v2026.02.01] - 02-2026

### Maintenance: Documentation Improvements & UI Hint Fix

**UI Improvement (Issue #53):**
- Added hint text to the Configure page so users know to submit the first page to reach Notification & Advanced settings. Previously the settings page existed but users couldn't easily find it and had to edit config files directly.

**Documentation:**
- README: Clarified Raspberry Pi bridge/proxy guidance for new firmware users - updated messaging to lead with "no bridge needed, PVS connects directly over WiFi" rather than just explaining why bridges don't work
- README: Added IP reservation reminder to WiFi WAN connection instructions
- TROUBLESHOOTING.md: Added "Old Firmware Only" callout to PVS USB Power section so new firmware users aren't confused by Raspberry Pi hardware guidance that doesn't apply to them
- TROUBLESHOOTING.md: Clarified that RPi proxies are not compatible with new firmware while VLAN/LAN port setups still work

---

## [v2025.12.4] - 12-21-2025

### Bug Fix: PVS5 New Firmware Installation Failure (Discussion #44)

**Fixed "invalid flow" error when installing integration on PVS5 systems with new firmware**
- **Problem**: Users with PVS5 firmware `0.0.25.5408` (and similar) couldn't install the integration - received "invalid flow" error during setup
- **Root Cause**: New PVS5 firmware returns BUILD in format `"2025.11, Build 5408"` (string with version prefix), breaking firmware detection logic that expected plain integer or string number
- **Impact**: Integration completely unable to install on affected PVS5 systems after firmware update

**The Fix:**
- Added `parse_build_number()` function to handle multiple BUILD formats from different firmware versions
- Supports formats:
  - PVS5 new: `"2025.11, Build 5408"` → extracts `5408`
  - PVS6 string: `"61846"` → converts to `61846`
  - PVS6 integer: `61846` → returns as-is
  - PVS5 dotted: `"0.0.25.5408"` → extracts `5408`
- Enhanced logging shows both raw and parsed BUILD values for debugging
- Gracefully falls back to legacy detection if BUILD format is unparseable

**Files Modified:**
- `config_flow.py`: Lines 22-73 - Added `parse_build_number()` function
- `config_flow.py`: Lines 97-107 - Updated `get_supervisor_info()` to parse BUILD before returning

**Firmware Detection Logic:**
- BUILD < 61840: Old firmware (uses legacy dl_cgi endpoint, no authentication)
- BUILD >= 61840: New firmware (uses pypvs library with authentication)

**User Impact:**
- PVS5 systems with new firmware can now install the integration successfully
- Firmware detection works correctly regardless of BUILD format variations
- Better error messages when BUILD format is unexpected
- No impact on existing PVS6 installations

**Issues Addressed:**
- Discussion #44 - Fixed installation failure on PVS5 new firmware

---

## [v2025.12.3] - 12-15-2025

### Bug Fix: Multi-Module Battery Systems Not Detected (Issue #42)

**Fixed battery systems with 4+ modules being silently rejected during data processing**
- **Problem**: Battery systems with multiple modules (4-5+ batteries) were not creating entities in Home Assistant
- **Root Cause**: Serial validation in `data_processor.py` rejected device serials longer than 50 characters
- **Impact**: Large battery installations (like sid's 4-module system with 72-char serial) were completely ignored

**The Fix:**
- Increased serial validation limit from 50 to 150 characters
- Multi-module battery serials can be 70+ characters: base hub (12 chars) + each module (15 chars each)
- Still protects against truly corrupted data (>150 chars)
- Added explanatory comment for future maintainers

**Files Modified:**
- `data_processor.py`: Lines 221-226 - Increased serial length validation limit

**Serial Format Examples:**
- 2-module system: `00001D5A134A_M00122147A2165_M00122147A2157` (42 chars) - Always worked
- 4-module system: `00001C398F32_M00122132A10D3_M00122125A0B6F_M00122132A0EBD_M00122132A10D0` (72 chars) - Now works!

**User Impact:**
- Battery systems with 4+ modules now properly detected and create all ESS entities
- State of Charge, Power, Temperature, and all battery sensors now appear correctly
- No impact on existing installations (backward compatible)

**Issues Addressed:**
- Issue #42 - Fixed large multi-module battery systems not creating entities

---

## [v2025.12.2] - 12-12-2025

### Bug Fix: Stale Power Values at Night (Issue #41)

**Fixed inverters showing non-zero power values when offline at night**
- **Problem**: Cached inverters retained last production values (e.g., showing 1.7W at 11 PM when offline)
- **Root Cause**: Cache restoration preserved all field values including stale power readings from sunset
- **Impact**: Energy dashboards and graphs showed misleading "ghost production" during nighttime hours

**The Fix:**
- Added `_sanitize_cached_inverter()` function to zero out power-related fields when restoring from cache
- Zeroed fields: power (kW), current (A), voltage (V), frequency (Hz), MPPT power/current/voltage
- Preserved fields: lifetime production (cumulative, doesn't change), temperature, device info
- Applied during nighttime cache restoration when inverters go offline

**Files Modified:**
- `__init__.py`: Lines 516-553 - Added `_sanitize_cached_inverter()` function
- `__init__.py`: Lines 991-995 - Applied sanitization during cache restoration

**User Impact:**
- Inverter power sensors now correctly show 0W when panels offline at night
- Eliminates confusing "ghost production" in energy dashboards and graphs
- Cached inverter structure preserved (prevents entities from disappearing)
- Temperature and lifetime production remain accurate

**Issues Addressed:**
- Issue #41 - Fixed stale power values showing in nighttime graphs

---

### Bug Fix: Timestamp Accuracy (DATATIME Field)

**Fixed DATATIME timestamps to reflect actual PVS measurement time**
- **Problem**: DATATIME field was stamped with when integration processed data (datetime.utcnow()), not when PVS measured it
- **Root Cause**: pypvs provides actual measurement timestamp in `last_report_date`, but converter was ignoring it
- **Impact**: Cache files showed misleading timestamps, making it hard to diagnose stale data issues (Issue #39)

**The Fix:**
- Convert pypvs `last_report_date` (Unix timestamp) to DATATIME format instead of using current time
- Applies to: Inverters, Meters, ESS/Battery devices, Transfer Switches
- PVS/Gateway continues using current time (no `last_report_date` available)

**Files Modified:**
- `pypvs_converter.py`: Lines 9, 111, 145, 210, 238 - Added timezone import and fixed DATATIME conversion

**User Impact:**
- DATATIME now shows when PVS hardware measured the data, not when integration converted it
- Cache files accurately reflect measurement timestamps for diagnostics
- Helps identify stale cached data during Issue #39 debugging

**Issues Addressed:**
- Issue #39 - Improved diagnostic capability by showing accurate measurement timestamps

---

### Enhancement: Last Reported Timestamp Sensor (NEW)

**Added "Last Reported" sensor for each inverter showing when PVS last measured data**
- **Purpose**: Match pvs-hass functionality and provide visibility into data staleness (Issue #39)
- **Benefit**: Instantly see if inverter data is current or stale at a glance
- **Display**: Shows as relative time ("3 hours ago") in HA UI, click to see actual timestamp

**The Implementation:**
- Added INVERTER_LAST_REPORTED sensor using SensorDeviceClass.TIMESTAMP
- Reads from DATATIME field (now accurate thanks to timestamp fix above)
- Converts DATATIME string format to datetime object for HA timestamp display
- HA automatically displays as relative time with full date/time on click

**Files Modified:**
- `const.py`: Lines 604-612 - Added INVERTER_LAST_REPORTED sensor definition
- `sensor.py`: Lines 363-378 - Added DATATIME to datetime conversion for TIMESTAMP sensors

**User Impact:**
- Each inverter now has "Last Reported" sensor showing measurement age
- Easier to identify stale inverter data during Issue #39 debugging
- Matches pvs-hass feature parity

---

### Enhancement: Increased Inverter Sensor Precision (3 Decimals)

**Added 3 decimal precision to inverter sensors matching pvs-hass**
- **Purpose**: Show precise values and match pvs-hass for direct comparison (requested by user in Issue #39)
- **Benefit**: Better visibility during low light conditions, precise daily production tracking
- **Matches**: pvs-hass where they explicitly set 3 decimal precision

**The Fix:**
- Added `suggested_display_precision: 3` to inverter energy/current sensors:
  - Lifetime Production: 3 decimals (2,329.650 kWh)
  - Production Current: 3 decimals (0.005 A)
  - MPPT Current: 3 decimals (0.035 A)

**Files Modified:**
- `const.py`: Lines 530, 556, 584 - Added suggested_display_precision: 3 to INVERTER_NET_KWH, INVERTER_AMPS, and INVERTER_MPPT_A
- `sensor.py`: Line 293 - Added `suggested_display_precision` parameter to SunPowerSensor.__init__()
- `sensor.py`: Lines 327-330 - Added `suggested_display_precision` property to expose precision to Home Assistant
- `sensor.py`: Line 191 - Pass `suggested_display_precision` from sensor config during entity creation

**User Impact:**
- Lifetime production and current sensors now show 3 decimal places
- Matches pvs-hass display for easier comparison
- No action required - display automatically updates after integration reload

---

## [v2025.12.1] - 2025-12-07

### Bug Fix: Virtual Production Meter "KWh To Grid" Sensor

**Removed misleading "KWh To Grid" sensor from virtual production meters**
- **Problem**: Virtual production meters incorrectly created a "KWh To Grid" sensor that duplicated the "Lifetime Power" value
- **Root Cause**: Virtual meters don't have CT clamps and can't measure grid flow, but were creating `neg_ltea_3phsum_kwh` field anyway
- **Impact**: Users saw a misleading sensor showing the same value as production, not actual grid export

**The Fix:**
- Removed `neg_ltea_3phsum_kwh` field from virtual production meter creation
- Virtual meters now only show production-related sensors (Lifetime Power, Power, Frequency, etc.)
- Matches krbaker's original behavior

**Files Modified:**
- `data_processor.py`: Line 138 - Removed neg_ltea_3phsum_kwh from virtual meter

**User Impact:**
- Virtual production meter no longer shows misleading "KWh To Grid" sensor
- **BREAKING CHANGE**: Existing "KWh To Grid" entity on virtual meters will become unavailable - users should delete this orphaned entity from Settings → Devices & Services → Enhanced SunPower → Virtual Production Meter
- Only real consumption meters (with CT clamps) should have "KWh To Grid" sensors

---

### Bug Fix: Old Firmware 403 Error Messaging

**Improved error messages for old firmware 403 errors**
- **Problem**: Old firmware (BUILD < 61840) users experiencing 403 errors received confusing error messages about authentication
- **Root Cause**: Old firmware doesn't use authentication, so 403 errors indicate network/hardware issues, not auth problems
- **Impact**: Users were confused about whether they needed to configure authentication or restart their hardware

**The Fix:**
- Old firmware 403 errors now show clear network/hardware issue messages
- Error messages suggest specific recovery actions: "Try restarting your Raspberry Pi (if using proxy) and/or PVS"
- Eliminates false authentication error messages for old firmware
- New firmware (BUILD >= 61840) continues to handle 403 as potential auth errors with re-auth attempts

**Files Modified:**
- `__init__.py`: Lines 871-891 - Improved error messaging for old firmware 403 errors

**User Impact:**
- Old firmware users get actionable error messages with specific recovery steps
- No more confusion about authentication requirements on old firmware
- New firmware users unaffected - re-auth logic continues working as designed

**Issues Fixed:**
- Issue #35 - Old firmware 403 errors showing confusing messages

---

### Diagnostic Enhancement: pypvs Return Value Logging

**Added diagnostic logging to track pypvs library data returns (Issue #39)**
- **Problem**: Some users experiencing stuck inverter values (showing 0W or stale data from previous days)
- **Root Cause**: Unknown - investigating if pypvs library is returning empty inverter data
- **Diagnostic Tool**: New logging shows exactly what pypvs returns each poll cycle

**The Enhancement:**
- Logs inverter/meter/gateway counts from pypvs after each poll
- INFO level: Normal operation shows device counts
- WARNING level: Alerts when 0 inverters returned during daytime (sun above horizon)
- Helps diagnose whether stuck inverter issue is pypvs library bug or integration issue

**Files Modified:**
- `__init__.py`: Lines 783-795 - Added pypvs return value logging after polling

**User Impact:**
- Users experiencing stuck inverter issues can provide logs showing pypvs return counts
- Helps differentiate between pypvs library failures vs integration cache issues
- No functionality changes - purely diagnostic logging

**Log Examples:**
```
INFO [custom_components.sunpower] pypvs returned 24 inverters, 2 meters, gateway=present
WARNING [custom_components.sunpower] ⚠️ pypvs returned 0 inverters during daytime (sun elevation: 45.3°) - possible pypvs issue
```

**Issues Being Investigated:**
- Issue #39 - Stuck inverter values requiring HA restart to clear

---

## [v2025.11.10] - 2025-11-15

### Bug Fix: Battery SOC Display (100x Too High)

**Fixed battery state of charge showing 3100% instead of 31%**
- **Problem**: Battery SOC, Customer SOC, and SOH displaying 100x too high (3100% instead of 31%)
- **Root Cause**: pypvs v0.2.7 changed to return percentages already multiplied by 100, but our converter multiplied by 100 again
- **Impact**: Made battery charge levels misleading; displayed "3100%" when actual charge was 31%

**The Fix:**
- Removed `* 100` multiplication in pypvs_converter.py for SOC/SOH fields
- pypvs now provides percentages directly (0-100 range), no conversion needed
- Battery percentages now display correctly

**Files Modified:**
- `pypvs_converter.py`: Lines 190-192 - Removed percentage multiplication for soc_val, customer_soc_val, soh_val

**User Impact:** Battery control users with pypvs 0.2.7 - battery charge percentages now show correctly

---

## [v2025.11.9] - 2025-11-14

### CRITICAL Bug Fix: Deploy Script Breaking manifest.json

**Fixed deploy script silently stripping pypvs version requirement**
- **Problem**: Deploy script was using stale manifest data, causing `pypvs>=0.2.7` to revert to just `pypvs`
- **Root Cause**: Script loaded old staging manifest for version calculation, then used that stale data when writing updated manifest (instead of reloading after copying from VM)
- **Impact**: Users weren't getting pypvs 0.2.7 automatically, causing MPPT crashes and other issues. Affected all releases since pypvs requirement was added.

**The Fix:**
- Reload manifest.json after copying from VM to get current requirements
- Ensures pypvs version requirement (and all other fields) are preserved

**Files Modified:**
- `deploy_to_github.py`: Lines 380-382 - Reload manifest after copying before updating version

**⚠️ All Previous v2025.11.x Releases Affected:** If you installed any v2025.11.5-11.8 release, update to v2025.11.9 to get correct pypvs requirement!

---

## [v2025.11.8] - 2025-11-14

### CRITICAL Bug Fix: pvs_object Not Stored in hass.data

**Fixed battery control select entities not being created (final piece)**
- **Problem**: Even with battery detected and new firmware, select entities never created - log shows "Battery control requires new firmware (pypvs), skipping selects"
- **Root Cause**: `pvs_object` created during setup but never stored in `hass.data`, so `select.py` couldn't access it
- **Impact**: Battery control completely non-functional even after v2025.11.7 battery detection fix

**The Fix:**
- Store `pvs_object` in `hass.data[DOMAIN][entry.entry_id]` alongside coordinator
- `select.py` can now successfully retrieve `pvs_object` and create select entities

**Files Modified:**
- `__init__.py`: Line 1063 - Added `"pvs_object": pvs_object` to hass.data storage

---

## [v2025.11.7] - 2025-11-14

### CRITICAL Bug Fix: Battery Detection Completely Broken

**Fixed battery control select entities never being created**
- **Problem**: Battery control select entities (`select.battery_control_mode`, `select.battery_reserve_percentage`) never appeared, even with battery systems detected
- **Root Cause**: `select.py` checking for non-existent `coordinator.data["devices"]` instead of checking top-level device type keys
- **Impact**: Battery control feature completely non-functional since v2025.11.3

**The Fix:**
- Changed detection to check `coordinator.data.keys()` for battery device types
- Now correctly detects "Energy Storage System", "ESS", "Battery", etc. in coordinator data structure
- Matches how `sensor.py` and `binary_sensor.py` detect devices

**Files Modified:**
- `select.py`: Lines 46-51 - Fixed battery detection to check data structure keys

---

### CRITICAL Bug Fix: MPPT Backwards Compatibility Broken

**Fixed integration crash for users without pypvs 0.2.7**
- **Problem**: v2025.11.5 completely broken, all polling crashes with `AttributeError: 'PVSInverter' object has no attribute 'last_mppt_power_kw'`
- **Root Cause**: MPPT code assumed pypvs 0.2.7 attributes exist, didn't check for backwards compatibility
- **Impact**: Integration completely non-functional, no data polling, all entities unavailable

**The Fix:**
- Use `getattr()` with fallback for MPPT attributes (works with any pypvs version)
- Falls back to AC values if MPPT attributes don't exist (pypvs < 0.2.7)
- Home Assistant doesn't always auto-upgrade pypvs immediately, need backwards compatibility

**Files Modified:**
- `pypvs_converter.py`: Lines 107-109 - Added getattr() for MPPT fields with fallback

**⚠️ v2025.11.5 Users:** Update to v2025.11.6 immediately, v2025.11.5 is broken!

---

### Bug Fix: Old Firmware False Authentication Errors

**Fixed confusing "Authentication required" notifications for old firmware users**
- **Problem**: Users with old firmware (BUILD < 61840) receiving "The new firmware requires authentication but login failed" notifications when PVS temporarily returns HTTP 403 errors (bridge failures, network glitches)
- **Root Cause**: Legacy `SunPowerMonitor` code treating all 401/403 responses as authentication failures, even when no auth is configured (old firmware mode)
- **Impact**: Users unable to use automation scripts to recover from transient PVS/bridge failures, forced to reconfigure integration

**The Fix:**
- Old firmware mode now treats 401/403 as generic connection failures (not auth errors)
- Error message clarified: "PVS connection failed: HTTP 403 (old firmware should not require authentication)"
- Allows `consecutive_failures` counter to increment normally for automation-based recovery
- No more confusing "check PVS serial number" prompts for old firmware users

**Why This Happens:**
Old firmware doesn't require authentication, so HTTP 403 errors indicate:
- Raspberry Pi bridge offline/glitching
- Network connectivity issues
- PVS hardware temporarily unresponsive
- NOT an authentication problem

**Files Modified:**
- `sunpower.py`: Lines 143-144, 176-179 - Added old firmware detection and proper error handling for 401/403

**Issues Fixed:**
- Issue #35 - False authentication errors on old firmware with transient 403 responses

---

## [v2025.11.5] - 2025-11-14

### Bug Fix: Battery Control Select Entities Not Created (New Firmware)

**Fixed battery control select entities not appearing for new firmware users with batteries**
- **Problem**: Users with new firmware (BUILD >= 61840) and battery systems could not see `select.battery_control_mode` or `select.battery_reserve_percentage` entities
- **Root Cause**: Integration attempting to poll legacy ESS endpoint even for new firmware, causing AttributeError crash before select entities could be created
- **Impact**: Battery control feature completely non-functional for new firmware users

**The Fix:**
- Skip legacy ESS polling for new firmware (pypvs already includes ESS data in main response)
- Only call `sunpower_monitor.energy_storage_system_status_async()` when using old firmware
- Added debug logging to clarify when pypvs battery data is being used

**Files Modified:**
- `__init__.py`: Lines 910, 935-936 - Added check for `sunpower_monitor` before legacy ESS polling

**Issues Fixed:**
- Discussion #28 - Battery control entities not appearing for deltaxiii

---

### Enhancement: MPPT Data Now Uses DC Values

**Updated MPPT sensors to show actual DC voltage/current/power from solar panels**
- **Previous Behavior**: MPPT sensors showed AC values (~240V) as fallback when pypvs didn't provide DC data
- **New Behavior**: Uses actual DC MPPT data from pypvs v0.2.7+ (typically 30-60V DC from panels)
- **Requires**: pypvs >= 0.2.7 (automatically installed/updated by Home Assistant)

**MPPT Fields Now Accurate:**
- `v_mppt1_v`: DC voltage from panel (e.g., 57V instead of 240V AC)
- `i_mppt1_a`: DC current from panel
- `p_mppt1_kw`: DC power from panel

**Files Modified:**
- `pypvs_converter.py`: Lines 106-108 - Updated to use `last_mppt_voltage_v`, `last_mppt_current_a`, `last_mppt_power_kw` with AC fallback
- `manifest.json`: Line 16 - Updated pypvs requirement to >= 0.2.7

**Issues Fixed:**
- Issue #14 - MPPT voltage showing AC values instead of DC

---

## [v2025.11.4] - 2025-11-12

### Critical Bug Fix: krbaker Migration Statistics Issue

**Fixed negative lifetime energy values after migrating from krbaker integration**
- **Problem**: Users migrating from krbaker seeing massive negative energy spikes (e.g., -7,573 kWh)
- **Root Cause**: State class mismatch between krbaker (TOTAL) and Enhanced SunPower (TOTAL_INCREASING)
- **Impact**: Home Assistant statistics engine tried to reconcile the state class change, creating incorrect adjustments

**State Classes Reverted for Migration Compatibility:**
- `METER_TO_GRID`: Changed from `TOTAL_INCREASING` → `TOTAL` (matches krbaker)
- `INVERTER_NET_KWH`: Changed from `TOTAL_INCREASING` → `TOTAL` (matches krbaker)
- `METER_NET_KWH`: Already `TOTAL` (no change needed)

**Why This Matters:**
- `TOTAL` state class allows values to increase or decrease (handles PVS float precision variations)
- `TOTAL_INCREASING` enforces strictly increasing values (causes HA statistics reconciliation issues)
- Matching krbaker's state classes prevents HA from adjusting statistics during migration

**Existing Users:**
- If you already migrated and have negative spikes, you'll need to clean up HA statistics database
- See [MIGRATION.md](docs/MIGRATION.md) for statistics cleanup instructions
- New migrations after v2025.11.4 will not experience this issue

**Files Modified:**
- `const.py`: Lines 346, 529 - Reverted state classes to TOTAL

**Issues Fixed:**
- Issue #33 - Negative lifetime energy after krbaker migration

---

## [v2025.11.3] - 2025-11-10

### New Feature: Battery Control (SunVault)

**Added ability to control battery modes and reserve percentage directly from Home Assistant**
- New select entities for battery systems (requires new firmware BUILD >= 61840)
- Control battery operating mode: Self Supply, Cost Savings, Emergency Reserve
- Set minimum reserve percentage (10%-100% in 10% increments)
- Enable TOU (Time-of-Use) optimization via automations
- Real-time sync of current battery settings

**Select Entities Created (battery systems only):**
1. `select.battery_control_mode` - Switch between operating modes
2. `select.battery_reserve_percentage` - Set minimum battery reserve

**Battery Modes:**
- **Self Supply**: Use battery to offset home consumption (default)
- **Cost Savings**: Charge during off-peak, discharge during peak hours (TOU optimization)
- **Emergency Reserve**: Preserve battery for backup power only

**Example Automation (TOU):**
```yaml
automation:
  - alias: "Battery: Cost Savings During Peak Hours"
    trigger:
      - platform: time
        at: "15:00:00"
    condition:
      - condition: template
        value_template: "{{ now().month >= 10 or now().month <= 4 }}"
    action:
      - service: select.select_option
        target:
          entity_id: select.battery_control_mode
        data:
          option: "Cost Savings"
```

**How it works:**
- Integration polls battery config every polling interval
- Reads current mode from ESS status (already polled, no extra API call)
- Polls `min_customer_soc` separately (1 additional API call per poll)
- Select entities display current values in dropdowns
- User changes dropdown → writes to PVS → refreshes coordinator data
- Changes apply within seconds (PVS may delay if battery state prevents mode change)

**Safety Features:**
- Only created for systems with detected battery + new firmware
- Input validation (only allowed modes/percentages accepted)
- Warning logged if reserve set to 100% (battery won't discharge)
- All changes logged at INFO level for audit trail
- PVS may reject mode changes if battery charge too low (safety feature)

**Requirements:**
- SunVault or compatible battery system
- New firmware (BUILD >= 61840) with authentication
- Integration configured with PVS password (auto-detected during setup)

**Important Notes:**
- **Low battery behavior**: PVS may automatically revert from Emergency Reserve to Self Supply if battery charge is below the reserve threshold
- **100% reserve warning**: Setting reserve to 100% prevents battery from discharging for home use (backup only)
- **Mode change delays**: Changes may take a few moments to apply on PVS
- **Summer vs Winter**: TOU optimization most useful during winter months when solar production is lower

**Files Modified:**
- `select.py` (NEW): Lines 1-235 - Battery control select entities
- `__init__.py`: Line 109 (added "select" to PLATFORMS), Lines 934-966 (battery config polling)
- `const.py`: Battery mode constants

**Performance Impact:**
- +1 API call per poll for battery systems (min_customer_soc polling)
- Negligible memory impact (~80 bytes for battery_config data)

**Testing Status:**
- ✅ Syntax validated
- ✅ Entity creation logic verified
- ⚠️ Awaiting real-world testing with battery system

**Documentation:**
- See `battery_tou_automation_example.yaml` for comprehensive automation examples
- See `BATTERY-CONTROL-AUDIT.md` for detailed safety analysis and testing recommendations

**Credits:**
- Feature requested by @dlp688 (Discussion #28)
- Battery mode values confirmed by @maxroberts999 via testing
- API documentation from Reddit community and pypvs library

---

### Enhancement: New Inverter Discovery Notification

**Added notifications when new/replacement inverters are discovered**
- Users now receive notification when replacement or additional inverters are added
- Shows how many new inverters were discovered and total count
- Distinguishes between initial discovery (first time) and subsequent additions
- Uses `force_notify=True` so notifications always appear

**Example notification:**
> ☀️ New Inverters Detected!
>
> Enhanced SunPower discovered 2 new inverters and created all sensor entities.
>
> Total inverters now: 32

**How it works:**
- Stores list of known inverter serials in config entry (persists across HA restarts)
- Compares current inverters against this persistent list to identify genuinely new ones
- Only adds new inverters to the list, never removes (prevents false "new inverter" notifications when inverters temporarily go offline)
- Initial setup: Adds all inverters to known list and notifies once
- Later additions: Only notifies about genuinely new inverters not in the known list

**Important Notes:**
- **One-time migration notification:** On first update to v2025.11.3, you'll receive a notification about all your existing inverters as the system builds the initial known inverter list. This is expected and will only happen once.
- **Offline inverters:** Temporarily offline inverters (failures, nighttime issues) remain in the known list, so they won't trigger "new inverter" notifications when they recover
- **Replaced inverters:** Physically replaced inverters are correctly detected as new and trigger notifications
- **Old inverter cleanup:** Serial numbers of permanently removed inverters stay in the config (harmless, minimal storage). Delete and re-add the integration if you want to clean up historical serials.

**Files Modified:**
- `sensor.py`: Lines 103, 131-145, 215-275 - Persistent inverter tracking and notification logic

**Impact:**
- Users know immediately when new/replacement inverters come online
- No false "new inverter" notifications on HA restarts or temporary failures
- Helpful for confirming replacement inverters are recognized
- Works correctly with health monitoring (24-hour persistent error tracking)

---

### Bug Fix: RuntimeWarning in Coordinator Listener

**Fixed "coroutine was never awaited" warning in entity discovery**
- Home Assistant logs showed RuntimeWarning from update_coordinator.py
- Warning: "coroutine 'async_setup_entry.<locals>._async_add_entities_when_ready' was never awaited"
- Coordinator listener callback was async but called synchronously

**Root Cause:**
- `coordinator.async_add_listener()` expects a synchronous callback function
- We were passing an async function, which never got awaited
- Caused runtime warnings and potentially prevented dynamic discovery from working

**The Fix:**
- Changed listener callback from async to sync function
- Use `hass.async_create_task()` to schedule the async entity creation work
- Callback now properly executes without warnings

**Files Modified:**
- `sensor.py`: Lines 67-74 - Synchronous callback with scheduled async task
- `binary_sensor.py`: Lines 56-63 - Synchronous callback with scheduled async task

**Impact:**
- No more RuntimeWarning in logs
- Dynamic discovery now works reliably
- Proper async/await handling for entity creation

---

### Bug Fix: Dynamic Device Discovery Not Working

**Fixed new inverters not being auto-discovered after initial setup**
- When users replaced failed inverters, new units weren't automatically discovered
- Integration only listened for new devices during initial setup (when no data exists)
- Once data was present, the coordinator listener was never set up
- New inverters added later would never appear without deleting/re-adding the integration

**Root Cause:**
- `sensor.py` and `binary_sensor.py` only created coordinator listeners in the "no data" code path
- After initial setup with data present, no listener existed for ongoing device discovery
- The `created_entities` tracking system worked correctly, but was never called for new devices

**The Fix:**
- Moved coordinator listener setup outside the conditional block in both files
- Listener now always active, handling both initial setup AND ongoing discovery
- New inverters will auto-discover on next poll cycle (default: 5 minutes)

**Files Modified:**
- `sensor.py`: Lines 65-87 - Coordinator listener now always active
- `binary_sensor.py`: Lines 54-76 - Coordinator listener now always active

**Impact:**
- New inverters auto-discovered within one polling cycle (no integration reload needed)
- Replacement inverters appear automatically after PVS recognizes them
- Battery systems added later will be auto-discovered
- Users no longer need to delete/re-add integration for new devices

---

### Bug Fix: Firmware Upgrade Notification TypeError

**Fixed crash in firmware upgrade notification**
- When PVS firmware was upgraded, health check threw TypeError every 5 minutes
- Error: "notify_firmware_upgrade() takes 5 positional arguments but 6 were given"
- Notification system failed silently, users never received firmware upgrade alerts

**Root Cause:**
- `check_firmware_upgrade()` in `health_check.py` called notification function with 6 arguments
- `notify_firmware_upgrade()` in `notifications.py` only accepts 5 arguments
- Extra `serial` argument passed but not needed (notification uses entry.unique_id)

**The Fix:**
- Removed unnecessary `serial` argument from function call (health_check.py:290)
- Function signature now matches: `notify_firmware_upgrade(hass, entry, cache, old_version, new_version)`

**Files Modified:**
- `health_check.py`: Line 290 - Removed extra `serial` argument

**Impact:**
- Firmware upgrade notifications now work correctly
- No more repeated TypeError errors in logs during firmware updates
- Users will receive proper notification when PVS firmware is upgraded

---

## [v2025.11.2] - 2025-11-05

### Bug Fix: Dynamic Device Discovery Not Working

**Fixed new inverters not being auto-discovered after initial setup**
- When users replaced failed inverters, new units weren't automatically discovered
- Integration only listened for new devices during initial setup (when no data exists)
- Once data was present, the coordinator listener was never set up
- New inverters added later would never appear without deleting/re-adding the integration

**Root Cause:**
- `sensor.py` and `binary_sensor.py` only created coordinator listeners in the "no data" code path
- After initial setup with data present, no listener existed for ongoing device discovery
- The `created_entities` tracking system worked correctly, but was never called for new devices

**The Fix:**
- Moved coordinator listener setup outside the conditional block in both files
- Listener now always active, handling both initial setup AND ongoing discovery
- New inverters will auto-discover on next poll cycle (default: 5 minutes)

**Files Modified:**
- `sensor.py`: Lines 65-87 - Coordinator listener now always active
- `binary_sensor.py`: Lines 54-76 - Coordinator listener now always active

**Impact:**
- New inverters auto-discovered within one polling cycle (no integration reload needed)
- Replacement inverters appear automatically after PVS recognizes them
- Battery systems added later will be auto-discovered
- Users no longer need to delete/re-add integration for new devices

---

### Bug Fix: Firmware Upgrade Notification TypeError

**Fixed crash in firmware upgrade notification**
- When PVS firmware was upgraded, health check threw TypeError every 5 minutes
- Error: "notify_firmware_upgrade() takes 5 positional arguments but 6 were given"
- Notification system failed silently, users never received firmware upgrade alerts

**Root Cause:**
- `check_firmware_upgrade()` in `health_check.py` called notification function with 6 arguments
- `notify_firmware_upgrade()` in `notifications.py` only accepts 5 arguments
- Extra `serial` argument passed but not needed (notification uses entry.unique_id)

**The Fix:**
- Removed unnecessary `serial` argument from function call (health_check.py:290)
- Function signature now matches: `notify_firmware_upgrade(hass, entry, cache, old_version, new_version)`

**Files Modified:**
- `health_check.py`: Line 290 - Removed extra `serial` argument

**Impact:**
- Firmware upgrade notifications now work correctly
- No more repeated TypeError errors in logs during firmware updates
- Users will receive proper notification when PVS firmware is upgraded

---

## [v2025.11.1] - 2025-11-01

### Bug Fix: Home Assistant State Class Violations

**Fixed "state is not strictly increasing" warnings for lifetime power sensors**
- Home Assistant Recorder was logging warnings every 15-30 minutes
- Lifetime power values were decreasing by tiny amounts (0.000122 kWh) due to floating point precision
- Violated HA's `total_increasing` state class requirement (values must only increase)

**Root Cause:**
- PVS returns slightly different floating point values for lifetime energy across polls
- Rounding errors caused values like 1665.559204 → 1665.559082 (decrease of 0.000122 kWh)
- Home Assistant's statistics system rejected these as invalid decreases

**The Fix:**
- Round all lifetime energy values to 2 decimal places (0.01 kWh = 10 Wh precision)
- Applied to inverters, meters, and virtual meters in both pypvs and legacy methods
- Values now only change by minimum 0.01 kWh, eliminating float jitter

**Files Modified:**
- `pypvs_converter.py`: Lines 95, 133, 150, 152 - Round lifetime energy for new firmware
- `data_processor.py`: Lines 136, 138 - Round lifetime energy for virtual meters (old firmware)

**Impact:**
- No more "state class total_increasing" warnings in Home Assistant logs
- Energy statistics remain accurate (10 Wh precision is more than sufficient)
- Both new firmware (pypvs) and old firmware (dl_cgi) fixed

---

### Enhancement: Nighttime Error Suppression & Auth Session Management

**Contributor:** Special thanks to [@jtooley307](https://github.com/jtooley307) for these improvements (PR #30)

**Nighttime Login Error Suppression (Sun Elevation Aware)**
- Suppresses expected "Login to the PVS failed" errors when sun is below horizon
- Prevents log spam during nighttime hours when inverters are offline/asleep
- Only filters errors when sun elevation < 0 degrees (nighttime)
- Daytime authentication errors remain visible for troubleshooting
- Applies to both pypvs inverter and meter updater loggers

**Why This Matters:**
- pypvs library throws "login failed" errors when inverters don't respond at night
- PVS is accessible, meters work, authentication works - inverters are just offline
- Generated hundreds of error messages every night (every 5-10 minutes)
- Now logs are clean at night while preserving visibility of real daytime issues

**Proactive Authentication Refresh (New Firmware)**
- Changed auth refresh interval from 3600s (1 hour) to 600s (10 minutes)
- Prevents session expiration errors before they occur
- Logging changed from INFO to DEBUG (reduces log noise)
- Only affects new firmware (BUILD >= 61840) using pypvs

**Additional Logging Improvements:**
- "No inverters found" message changed from WARNING to DEBUG (expected at night)
- Proactive re-auth messages now at DEBUG level (reduces routine log noise)

**Files Modified:**
- `__init__.py`: Lines 173, 686-692, 697-733 - Auth refresh + nighttime filter with sun elevation
- `pypvs_converter.py`: Line 110 - Logging level improvement

**Impact:**
- Dramatically cleaner logs during nighttime hours (no more "login failed" spam)
- Reduced authentication session failures through proactive refresh
- Real authentication problems during daytime remain visible
- Debug logging for routine operations (enable if troubleshooting needed)

---

## [v2025.10.20] - 2025-10-27

### Bug Fix: Incorrect Authentication Notifications for Old Firmware

**Fixed misleading auth failure notifications for old firmware users (BUILD < 61840)**
- Users with old firmware (legacy dl_cgi) were receiving "Authentication Failed" notifications
- Error occurred when polling failed and error message contained auth-related keywords
- Old firmware does NOT require authentication, notification was incorrect and misleading
- Caused notification spam (every poll cycle) for users experiencing network issues

**Root Cause:**
- `_handle_polling_error()` function checked for auth-related keywords in ALL error messages
- Function is ONLY called for legacy dl_cgi method (old firmware, no auth required)
- If old firmware error message contained words like "authentication" or "check pvs serial", showed wrong notification
- Notification said "new firmware requires authentication" when user actually has OLD firmware

**The Fix:**
- Removed auth-checking logic from `_handle_polling_error()` function (__init__.py lines 457-461)
- Now only shows standard polling failure notification for old firmware
- Auth-related notifications only appear for new firmware (pypvs) where they're appropriate

**Impact:**
- Old firmware users (BUILD < 61840) no longer see misleading "Authentication Failed" spam
- Standard polling failure notifications still shown (appropriate for the actual problem)
- New firmware users unaffected (don't use this error handler)

**Error Notification (OLD - Incorrect):**
```
🔒 CRITICAL: Enhanced SunPower Authentication Failed!
The new firmware requires authentication but login failed.
```

**Error Notification (NEW - Correct):**
```
❌ Enhanced SunPower polling failed.
URL: http://192.168.1.x/cgi-bin/dl_cgi?Command=DeviceList
Error: [actual error message]
```

**Files Modified:**
- `__init__.py`: Lines 457-461 - Removed misleading auth checks from legacy error handler

**Issues Fixed:**
- Issue #27 (BUILD 61829 user receiving auth failure notification spam)

---

## [v2025.10.19] - 2025-10-25

### Resilience Improvement: Integration Setup Failure Handling

**Fixed integration complete failure when PVS temporarily unreachable during Home Assistant startup**
- Integration now survives temporary PVS unavailability during HA restart
- Previously: If PVS unreachable during `async_setup_entry`, entire integration failed to load
- Now: Setup continues gracefully, coordinator handles authentication retry on first poll
- Entities show "unavailable" until PVS responds, then populate normally

**Root Cause:**
- `async_setup_entry` called `await pvs_object.setup(auth_password=auth_password)` (line 568)
- If PVS unreachable (network lag, PVS rebooting, etc.), exception was re-raised (line 573)
- `raise` statement killed entire integration setup before coordinator could be created
- Coordinator's excellent retry/fallback logic never had a chance to run

**The Fix:**
- Removed `raise` statement that killed integration setup (__init__.py line 573)
- Changed error log level from ERROR to WARNING (temporary condition)
- Set `cache.last_auth_time = 0` to mark authentication needed
- Coordinator's first poll attempts authentication and handles retry gracefully
- Leverages existing proactive re-auth and error handling logic (PR #23)

**Impact:**
- Integration survives HA restarts even if PVS temporarily offline/busy
- No more "failed to setup" errors from network timing issues
- Entities show as "unavailable" until PVS responds, then auto-recover
- Better user experience during PVS firmware updates, reboots, or network lag

**Error Condition:**
```
OSError: [Errno 113] Connect call failed ('192.168.1.73', 443)
pypvs.exceptions.PVSError: General error
Error setting up entry None for sunpower
```

**Files Modified:**
- `__init__.py`: Lines 572-575 - Removed fatal `raise`, added graceful degradation with coordinator retry

**When This Occurs:**
- Home Assistant restarts while PVS is rebooting
- Network comes up slower than HA during startup
- PVS performing maintenance operations
- Brief network connectivity issues during HA startup
- Any scenario where PVS temporarily unreachable at exact moment of integration setup

---

### New Feature: Polling Control Switch

**User-controlled polling enable/disable for nighttime disk I/O reduction**
- New switch entity: `switch.sunpower_{serial}_polling_enabled`
- Default: ON (polling enabled)
- Turn OFF: Coordinator skips PVS poll, returns cached data without network traffic
- Turn ON: Resumes normal PVS polling
- Entities retain last known values when polling disabled

**Diagnostic Integration:**
- New `POLLING_STATUS` diagnostic sensor shows "Enabled" or "Disabled"
- Cached data notification explains when polling disabled by user
- Clear visibility into current polling state

**Use Case:**
- Reduce PVS disk I/O during nighttime hours (potential log writes, varserver operations)
- User control via automations based on sun elevation, time, or other triggers
- Inverters offline at night anyway - no fresh data to collect

**Implementation:**
- Switch stored in `config_entry.options["polling_enabled"]` (persists across restarts)
- Coordinator checks flag at start of each poll cycle
- Returns cached data without PVS communication when disabled
- Notifications sent when switch toggled (with clear explanation)

**Sample Automation (Sun-Based):**
```yaml
automation:
  - alias: "Disable PVS polling at sunset"
    trigger:
      - platform: sun
        event: sunset
        offset: "+00:30:00"  # 30 minutes after sunset
    action:
      - service: switch.turn_off
        target:
          entity_id: switch.sunpower_{your_serial}_polling_enabled

  - alias: "Enable PVS polling before sunrise"
    trigger:
      - platform: sun
        event: sunrise
        offset: "-00:15:00"  # 15 minutes before sunrise
    action:
      - service: switch.turn_on
        target:
          entity_id: switch.sunpower_{your_serial}_polling_enabled
```

**Sample Automation (Time-Based):**
```yaml
automation:
  - alias: "PVS polling schedule"
    trigger:
      - platform: time
        at: "20:00:00"  # 8 PM - disable
      - platform: time
        at: "06:00:00"  # 6 AM - enable
    action:
      - service: >
          {% if now().hour == 20 %}
            switch.turn_off
          {% else %}
            switch.turn_on
          {% endif %}
        target:
          entity_id: switch.sunpower_{your_serial}_polling_enabled
```

**Files Modified:**
- `switch.py`: New file - polling control switch implementation (lines 1-103)
- `notifications.py`: Added `notify_polling_enabled()` and `notify_polling_disabled()` functions (lines 524-547)
- `notifications.py`: Updated `notify_using_cached_data()` to detect polling disabled (lines 444-450)
- `const.py`: Added `POLLING_STATUS` diagnostic sensor definition (lines 671-679)
- `__init__.py`: Added polling check in coordinator `async_update_data()` (lines 603-615)
- `__init__.py`: Updated `create_diagnostic_device_data()` to include `polling_status` field (line 176, 216, 235)
- `__init__.py`: Registered switch platform (line 109)

**User Request:**
- Requested in Issue #25 as alternative to built-in sun elevation polling logic
- User control preferred over automatic behavior
- Addresses potential PVS disk wear concerns from continuous polling

---

## [v2025.10.18] - 2025-10-23

### CRITICAL Bug Fix: Additional None-Check and Notification Logic

**Fixed firmware_build None comparison in health checks**
- Fixed crash in `health_check.py` during flash memory monitoring
- Error: `TypeError: '>=' not supported between instances of 'NoneType' and 'int'`
- Occurred every poll cycle when BUILD number unavailable (PVS5 systems, restricted networks)
- Non-fatal but filled logs with errors

**Fixed inverter discovery notification logic**
- Notification now fires only once on true first discovery (not on every HA restart)
- Added persistent flag `inverters_discovered_notified` to config entry
- Prevents notification at night when inverters offline (HA restart scenario)
- Debug log message when inverters rediscovered after restart

**Root Cause:**
- v2025.10.17 fixed config_flow.py firmware_build comparisons but missed health_check.py
- Flash memory threshold check: `85 if firmware_build >= 61840 else 0` crashed with None
- Inverter notification: `created_entities` set was in-memory only, cleared on every restart
- Entity recreation after restart triggered notification even though inverters not newly discovered

**The Fix:**
- Added `or 0` to firmware_build retrieval in health_check.py (line 362)
- Added persistent flag check before sending inverter notification (sensor.py lines 205-218)
- Updates config entry data to track notification sent across restarts

**Impact:**
- PVS5 users no longer see flash memory errors every poll cycle
- Inverter discovery notification fires once on true discovery, not every restart
- Clean logs, appropriate notifications

**Battery System Enhancement:**
- Added missing ESS lifetime energy sensors for Energy Dashboard
- `ESS_POS_LIFETIME_ENERGY` - Lifetime energy discharged (kWh)
- `ESS_NEG_LIFETIME_ENERGY` - Lifetime energy charged (kWh)
- Required for proper Energy Dashboard battery tracking

**Files Modified:**
- `health_check.py`: Line 362 - Added `or 0` for None-safe firmware_build comparison
- `sensor.py`: Lines 205-218 - Added persistent flag to track inverter discovery notification
- `battery_handler.py`: Lines 476-491 - Added missing ESS lifetime energy sensors

**Issues Fixed:**
- Discussion #21 (andreasplesch - PVS5 BUILD 5408 health check errors)
- Discussion #24 (cdug619 - Missing ESS lifetime energy sensors)

---

## [v2025.10.17] - 2025-10-22

### CRITICAL Bug Fix: Additional None-Check for Firmware Build

**Fixed remaining firmware_build None comparison crashes in config flow**
- Fixed crash in notifications step: `TypeError: '>=' not supported between instances of 'NoneType' and 'int'`
- Fixed crash in options flow when updating configuration
- Affects PVS5 systems and scenarios where firmware detection returns None

**Root Cause:**
- v2025.10.16 fixed initial BUILD comparison but missed subsequent uses
- When legacy detection doesn't return BUILD number, `firmware_build = None`
- Line 416 (notifications step): `if firmware_build >= 61840:` → TypeError crash
- Line 675 (options flow): `if firmware_build >= 61840:` → TypeError crash

**The Fix:**
- Added `or 0` to firmware_build retrieval: `firmware_build = self._basic_config.get("firmware_build", 0) or 0`
- Treats None as 0 (old firmware behavior) for flash memory threshold logic
- Setup completes successfully when BUILD unavailable

**UI Improvement:**
- Removed outdated "Setup during daylight hours recommended" warnings
- Nighttime installation fully supported since v2025.10.14
- Cleaner config flow descriptions

**Impact:** PVS5 users and restricted network scenarios can now complete full setup without crashes

**Files Modified:**
- `config_flow.py`: Lines 416, 675 - Added `or 0` for None-safe firmware_build comparison
- `translations/en.json`: Removed daylight hours warnings (setup and options flows)

**Issues Fixed:**
- Discussion #21 (andreasplesch - PVS5 BUILD 5408)
- Issue #22 (Originalme - PVS5 BUILD 5408)

---

## [v2025.10.16] - 2025-10-22

### CRITICAL Bug Fix: Config Flow Crash on Timeout

**Fixed TypeError crash when supervisor/info times out or is unreachable**
- Fixed crash: `TypeError: '>=' not supported between instances of 'NoneType' and 'int'`
- Config flow now properly falls back to legacy detection when supervisor/info unreachable
- Prevents setup failure when PVS network is restricted (filtered ports, firewalls, etc.)

**Root Cause:**
- When `/cgi-bin/dl_cgi/supervisor/info` times out or is blocked by firewall
- Function returns `build = None` with error message
- Line 142 tried to compare `None >= MIN_LOCALAPI_BUILD` → TypeError crash
- Config flow would fail with "Unknown error occurred"

**The Fix:**
- Added `or build is None` check before using build variable
- Forces fallback to legacy detection when build is None
- Config flow completes without crashing

**Impact:** Users with network restrictions (filtered ports, firewall rules) can now complete setup using legacy detection fallback

**Files Modified:**
- `config_flow.py`: Line 135 - Added None-check for build variable

---

## [v2025.10.15] - 2025-10-21

### CRITICAL Bug Fix: Setup Reliability

**Integration Setup Now Succeeds on First Attempt**
- Fixed "Failed to setup" error requiring integration reload to work
- Fixed "Invalid flow specified" errors during setup
- Removed pypvs discovery call that was timing out during setup
- Removed zeroconf auto-discovery that was causing setup conflicts
- Integration now uses serial number already validated in config flow
- Setup completes in seconds instead of timing out and failing

**Root Cause:**
- During setup, integration called `pvs_object.discover()` to get PVS serial number
- Discovery made multiple rapid requests to `/vars` endpoint
- PVS connection would timeout, causing setup failure
- User had to manually reload integration to retry setup
- Serial number was already collected and validated during config flow
- Zeroconf auto-discovery was running background processes that interfered with manual setup
- Multiple simultaneous discovery/setup processes caused "Invalid flow specified" errors

**The Fix:**
- Skip `discover()` call during setup
- Use serial number from `entry.unique_id` (already validated in config flow)
- Only call `pvs_object.setup()` for authentication (much faster)
- No more multiple rapid requests that could timeout
- Removed zeroconf auto-discovery - users manually add integration (more reliable)

**Impact:** **ALL users with new firmware (BUILD >= 61840)** - integration setup should now complete successfully on first attempt without requiring manual reload

**Files Modified:**
- `__init__.py`: Lines 556-565 - Removed `discover()` call, use serial from config flow
- `manifest.json`: Removed zeroconf section - no more auto-discovery

---

## [v2025.10.14] - 2025-10-20

### New Features

**Nighttime Installation Support**
- Setup now succeeds even when inverters are offline (nighttime installation)
- Dynamic entity discovery - entities created automatically when devices come online
- User notification when inverters discovered and all sensors created
- Coordinator listener pattern monitors for device availability
- No more "Install during daylight hours!" restriction

**Implementation:**
- Entity tracking prevents duplicate creation on coordinator updates
- Deferred entity creation for both sensors and binary sensors
- Hybrid field checking - only creates entities when field exists AND has value
- `notify_inverters_discovered()` notifies user when solar system fully monitored

**Impact:** Users can now install the integration anytime - entities will populate automatically at sunrise when inverters power on

**Files Modified:**
- `sensor.py`: Added coordinator listener, entity tracking, deferred creation logic
- `binary_sensor.py`: Same pattern for binary sensors
- `notifications.py`: Added `notify_inverters_discovered()` function
- `pypvs_converter.py`: Added STATE/STATEDESCR to ESS devices (was missing)

**Contributor:** Special thanks to [@jtooley307](https://github.com/jtooley307) for implementing this feature (PR #18)

---

### Technical Improvements

**Enhanced Exception Logging for Troubleshooting**
- Added full stack traces to config flow validation errors
- No user configuration required - visible in default Home Assistant logs
- Helps diagnose connection failures, authentication issues, and network problems
- Users can now provide complete error details in bug reports

**Impact:** Faster troubleshooting and diagnosis of setup issues without requiring debug mode

**Files Modified:**
- `config_flow.py`: Added `exc_info=True` to critical exception handlers (lines 53, 158, 172, 189)

---

## [v2025.10.13] - 2025-10-18

### Code Quality Improvements

**SunStrong Migration Moved to Standalone Tool (Experimental - Not Yet Released)**
- Removed in-integration migration code (converter.py deleted, __init__.py simplified)
- Created standalone Python script: `tools/migrate_from_sunstrong.py` (testing in progress)
- Cleaner integration code - no permanent migration logic in main codebase
- Migration tool will be announced after testing is complete

### New Features

**Transfer Switch Support (New Firmware)**
- Added transfer switch (PV Disconnect) device support for new firmware battery backup systems
- **Sensors**: Main breaker state, PV disconnect state, temperature, grid voltages (L1/L2), load voltages (L1/L2), supply voltage
- **Impact**: Battery backup users can now monitor transfer switch status in Home Assistant
- **File Modified**: pypvs_converter.py (lines 201-226) - Convert pypvs transfer_switches to legacy format
- **Note**: Sensor definitions already existed in const.py, just needed converter implementation

---

### CRITICAL Bug Fix: Battery SOC Showing Wrong Values (New Firmware)

**Battery State of Charge Fixed:**
- Fixed battery SOC showing 0.876% when it should show 87.6% (100x too small!)
- Fixed battery SOH (State of Health) showing wrong percentage
- Fixed customer SOC showing wrong percentage
- pypvs provides SOC as decimal (0-1), we weren't multiplying by 100 for percentage display

**Root Cause:**
- pypvs PVSESS model provides SOC/SOH as decimals: `0.876` = 87.6% charge
- pypvs_converter.py passed through raw decimal without conversion
- Result: "0.876%" displayed instead of "87.6%"
- Made batteries look nearly dead when they were actually healthy

**The Fix:**
- Multiply pypvs SOC/SOH values by 100 before conversion
- `soc_val * 100`, `customer_soc_val * 100`, `soh_val * 100`
- Now displays correct percentage values

**Impact:** **ALL new firmware users (BUILD >= 61840) with battery systems** - battery percentages now show correctly

**Files Modified:**
- `pypvs_converter.py`: Added percentage conversion for SOC/SOH fields (lines 178-181)

---

### Bug Fix: Missing Firmware/Hardware Versions (New Firmware)

**Firmware/Hardware Display Fixed:**
- Fixed "Firmware: Unknown Hardware: Unknown" showing for all inverters, meters, and ESS devices on new firmware
- Added placeholder values for pypvs devices until library provides actual firmware/hardware data
- pypvs library regression - old firmware dl_cgi provided these fields, new firmware pypvs doesn't

**Root Cause:**
- pypvs library models (PVSInverter, PVSESS, PVSMeter) don't include firmware/hardware version fields
- Only PVS Gateway provides software_version and hardware_version
- Old firmware dl_cgi provided: inverters (SWVER: "4.21.4", hw_version: "4403"), batteries (SWVER: "2.8", hw_version: "4.51")
- New firmware LocalAPI/varserver likely has this data but pypvs models don't extract it

**Temporary Fix (until pypvs updated):**
- Inverters: `SWVER: "pypvs"`, `HWVER: <model name>` (e.g., "AC_Module_Type_H")
- ESS devices: `SWVER: "pypvs"`, `HWVER: <model name>` (e.g., "SPWR-Equinox-model")
- Shows actual model instead of "Unknown" which looks broken to users

**Impact:** New firmware users (BUILD >= 61840) - devices now show placeholder firmware/hardware instead of "Unknown"

**GitHub Issue:** Opened issue with SunStrong/pypvs to add firmware/hardware fields to device models

**Files Modified:**
- `pypvs_converter.py`: Added SWVER/HWVER placeholders for inverters and ESS devices (lines 90-91, 175-176)

---

## [v2025.10.12] - 2025-10-16

### Bug Fix: New Firmware Battery Sensors (pypvs ESS Support)

**New Firmware Battery Sensors Fixed:**
- Fixed battery systems on new firmware (BUILD >= 61840) showing only "ESS State" binary sensor
- Added 15 new ESS sensor definitions that match pypvs PVSESS model field names
- pypvs ESS data now properly creates full battery sensor suite instead of just binary sensor

**Root Cause:**
- pypvs library DOES provide ESS data via PVSESS model with NEW field names (soc_val, customer_soc_val, power_3ph_kw, etc.)
- pypvs_converter.py successfully converted ESS data with these NEW field names
- BUT battery_handler.py ESS sensor definitions expected OLD field names (enclosure_humidity, agg_power, meter_a_current, etc.)
- sensor.py skips sensors when field doesn't exist in device data (lines 84-86)
- Result: All ESS sensors were skipped except binary sensor (which has no field validation)

**New Sensors Added (pypvs/new firmware only):**
- ESS State of Charge (soc_val) - Main battery charge percentage
- ESS Customer State of Charge (customer_soc_val) - Customer-visible SOC
- ESS State of Health (soh_val) - Battery degradation tracking
- ESS Power (power_3ph_kw) - Real-time battery charge/discharge rate
- ESS Battery Voltage (v_batt_v) - Total battery pack voltage
- ESS Inverter Temperature (t_invtr_degc) - Storage inverter thermal monitoring
- ESS Operating Mode (op_mode) - Current operational state
- ESS Charge/Discharge Limits (chrg_limit_pmax_kw, dischrg_lim_pmax_kw)
- ESS Cell Temperature Min/Max (min_t_batt_cell_degc, max_t_batt_cell_degc)
- ESS Cell Voltage Min/Max (min_v_batt_cell_v, max_v_batt_cell_v)
- ESS V1N/V2N Voltages (v1n_v, v2n_v)

**Impact:** New firmware users (BUILD >= 61840) with battery systems - now see full battery sensor suite instead of just binary sensor

**Files Modified:**
- `battery_handler.py`: Added 15 new pypvs ESS sensor definitions (lines 342-474)

---

### Bug Fix: Battery Detection on First Poll

**First-Poll Battery Detection Fixed:**
- Fixed battery systems not creating sensors until second integration restart
- Battery detection now checks fresh poll data immediately (was only checking cache)
- ESS endpoint now polled on first poll if batteries present in device list
- Fixes "only seeing ESS State binary sensor" issue for OLD firmware battery users

**Root Cause:**
- Battery detection relied on `cache.previous_pvs_sample` which is empty on first poll
- ESS endpoint was never polled until cache populated (required restart)
- Fresh data available but not checked for battery devices before ESS polling decision

**Impact:** Old firmware users (BUILD < 61840) with battery systems - ESS sensors now appear immediately on first restart

**Files Modified:**
- `__init__.py`: Added fresh data battery detection check (lines 858-868)

---

### New Features: Diagnostics Download

**Home Assistant Diagnostics Support:**
- Added native HA diagnostics download feature accessible from integration device page
- One-click download captures all troubleshooting data in single JSON file
- No Python installation or command-line access required - works on all platforms (Windows/Mac/Linux)

**Diagnostics Data Captured:**
- Complete raw PVS polling data (device list with all inverters, meters, batteries)
- Integration configuration (host, polling interval, thresholds, all settings)
- Coordinator state (update success, polling intervals, last update time)
- Device summary (counts by type: PVS, inverters, meters, batteries)
- Diagnostic stats (total polls, success rate, response times, consecutive failures)
- Battery detection status (if battery system was ever detected)
- Firmware tracking (last known BUILD number)
- Inverter health tracking (expected inverters, failure counts)

**Usage:** Navigate to integration device page → Click "Download diagnostics" → Share JSON file for support

**Files Added:**
- `diagnostics.py`: Comprehensive diagnostics data collection module

**Files Modified:**
- `__init__.py`: Added cache object to hass.data for diagnostics access

**Impact:** All users - simplifies troubleshooting and support requests

---

### Improvements: Automatic Re-Authentication (New Firmware)

**Automatic Session Recovery:**
- Added automatic re-authentication when PVS session cookies expire
- Transparent retry on authentication errors (401, 403, unauthorized)
- Prevents "authentication expired" repair notifications
- No user action required when sessions expire

**How It Works:**
1. Integration detects authentication error during polling
2. Automatically re-authenticates using stored password
3. Retries the poll operation seamlessly
4. Logs show: "⚠️ Authentication error detected" → "✅ Re-authentication successful"

**Cookie Inspection (Temporary):**
- Added debug logging to inspect PVS session cookie expiration times
- Helps understand PVS session behavior
- Will be removed once cookie behavior is documented

**Files Modified:**
- `__init__.py`: Added auth error detection and automatic retry logic (lines 749-790)
- `__init__.py`: Added cookie inspection logging after authentication (lines 619-634)

**Impact:** New firmware users (BUILD >= 61840) - prevents authentication interruptions from expired sessions

**Related Issue:** Addresses authentication stability issues similar to SunStrong Management pvs-hass#11

---

### Bug Fixes: Diagnostic Device Sensors

**PVS Uptime Sensor Fixed:**
- Fixed PVS Uptime showing 0% after integration restarts
- Changed calculation from broken time-based math to poll success rate
- Previous logic: `total_runtime - (failed_polls * 300)` resulted in negative values → 0%
- New logic: PVS Uptime now matches Poll Success Rate (both show same percentage)

**Consecutive Poll Failures Fixed:**
- Fixed sensor showing total failed polls instead of consecutive failures
- Now correctly resets to 0 on successful poll and increments only during consecutive failures

**Files Modified:**
- `__init__.py`: Lines 198-200 - Simplified uptime calculation to use success rate
- `__init__.py`: Line 228 - Fixed consecutive failures to use correct stat counter

**Impact:** All users - diagnostic sensors now report accurate values

---

### Improvements: Battery System Logging

**Reduced Log Spam:**
- Battery entity count now only logs at INFO when count changes (catches issues immediately)
- Normal ESS polling success moved to DEBUG level (was INFO every 30-60 seconds)
- First-time battery detection logs once at INFO: "Battery system detected - ESS polling will continue for all future polls"

**Enhanced Problem Detection:**
- Entity count changes logged at INFO: "Battery entity count changed: 3 → 0"
- Zero entities after processing logged at WARNING: "ESS data processed but no battery entities created (was 3)"
- Makes battery entity disappearance immediately visible without debug logging

**Impact:** Both old and new firmware - all SunVault/ESS battery users

**Files Modified:**
- `battery_handler.py`: Added one-time INFO log on first battery detection (lines 557-559)
- `__init__.py`: Changed ESS polling to only log INFO on entity count changes (lines 774-796)

**Debugging:** Enable debug logging to see every ESS poll attempt and result

---

## [v2025.10.11] - 2025-10-05

### New Features: Battery & Storage Health Monitoring

**ESS/Battery Sensors (New Firmware Only):**
Added 10 comprehensive battery sensors for pypvs users (BUILD >= 61840):
- State of Charge (SOC) - Current battery charge percentage
- State of Health (SOH) - Battery degradation tracking for long-term monitoring
- Power - Real-time battery charge/discharge rate (kW)
- Operating Mode - Current ESS operational state
- Battery Voltage - Total battery pack voltage
- Inverter Temperature - Storage inverter thermal monitoring
- Max Cell Temperature - Hottest battery cell temperature
- Min Cell Temperature - Coldest battery cell temperature
- Max Charge Power - System charge capability limit
- Max Discharge Power - System discharge capability limit

**PVS Flash Wear Monitoring:**
- Flash Wear % sensor - EMMC lifetime estimation (0x01 = 10%, 0x09 = 90%)
- Configurable daily alert threshold (default 90% wear = 10% remaining)
- Provides early warning before PVS storage failure
- Requires new firmware (BUILD >= 61840) with varserver query support

**Night-time Inverter Caching:**
- Inverters and virtual production meter now remain visible at night with last known daytime values
- Cache automatically preserves inverter data when they go offline after sunset
- Prevents entity unavailable/unknown states during night hours
- Works for both old and new firmware

**Automatic Discovery (Zeroconf):**
- Added PVS5 and PVS6 automatic discovery support
- Home Assistant now automatically detects PVS systems on network
- Pre-fills IP address during configuration for easier setup
- Works with both new and old firmware

**Dependency Updates:**
- Updated pypvs requirement to `>=0.2.4` (from unversioned)
- Ensures users get pypvs v0.2.4 bug fix: "Fixed sporadic issue while enumerating a PVS"
- Auto-updates on next HA restart/integration reload

### Critical Bug Fixes

**Battery Polling Stops After Hours (Issue #5):**
- **Problem:** Battery entities work initially but become unavailable after a few hours with no errors
- **Root Cause:** Battery detection re-checked every poll - when battery devices disappeared from PVS device list (STATE="error" is normal), ESS polling stopped entirely
- **Fix:** Battery detection now persistent once detected - ESS endpoint polled continuously regardless of PVS device list
- **Impact:** Both old and new firmware - all SunVault/ESS battery users
- **Files Modified:** `battery_handler.py` (lines 537-560), `__init__.py` (lines 153-154, 769-791)

**Health Check Startup Crash:**
- **Problem:** Integration blocked HA startup with error: "'set' object does not support item assignment"
- **Root Cause:** `cache.startup_notifications_sent` initialized as `set()` instead of `dict`
- **Fix:** Changed to dict initialization and updated all references from `.add()` to dict assignment
- **Impact:** Both old and new firmware - blocked flash wear/memory alerts and health checks
- **Files Modified:** `__init__.py` (line 141), `notifications.py` (line 250)

**Files Modified:**
- `pypvs_converter.py`: Fixed ESS converter to map all PVSESS model fields (lines 163-191)
- `const.py`: Added ESS_DEVICE_TYPE sensor definitions (lines 348-439), PVS_FLASH_WEAR sensor (lines 202-210)
- `__init__.py`: Added flashwear_type_b varserver query after pypvs update (lines 656-673), night-time inverter cache preservation (lines 694-718, 723-751), battery persistence fix (lines 153-154, 769-791), health check dict fix (line 141)
- `translations/en.json`: Added flash wear threshold labels and descriptions
- `manifest.json`: Added zeroconf discovery for PVS5/PVS6 systems (lines 21-28), updated pypvs requirement to >=0.2.4 (line 16)
- `battery_handler.py`: Persistent battery detection (lines 537-560)
- `notifications.py`: Fixed startup notification dict usage (line 250)

## [v2025.10.10] - 2025-10-04

### Critical Fix: Firmware Auto-Detection in Options Flow

**Problem:**
- Integrations created before firmware detection was added were missing `firmware_build` and `uses_pypvs` fields
- Without these fields, integration defaulted to old firmware mode (no authentication)
- Serial number was saved but ignored because uses_pypvs=False
- Caused "Authentication required but no PVS serial provided" errors

**Fix:**
- Options flow now auto-detects firmware from supervisor/info during reconfigure
- Automatically saves firmware_build and uses_pypvs to entry.data
- Upgrades existing integrations to have proper firmware detection

**Files Modified:**
- `config_flow.py`:
  - Added firmware auto-detection in OptionsFlowHandler (lines 490-499)
  - Save firmware_build and uses_pypvs to entry.data (lines 602-605)

## [v2025.10.9] - 2025-10-04

### Critical Bug Fix: Reconfigure Serial Not Saved

**Problem:**
- PVS serial number entered via Reconfigure was validated but never saved to configuration
- User could see serial in UI but code couldn't find it during authentication
- Caused "Authentication required but no PVS serial provided" errors

**Fix:**
- Added `pvs_serial_last5` to options dict in OptionsFlowHandler (config_flow.py line 613)
- Serial now properly saved when user reconfigures integration
- Works with existing serial lookup code that checks both entry.options and entry.data

**Files Modified:**
- `config_flow.py`: Added serial to options dict (line 613)

## [v2025.10.8] - 2025-10-04

### Diagnostic Fixes, Memory/Flash Percentage Support & Configuration Bug Fix

**Configuration Bug Fix:**
- **Reconfigure Serial Number**: Fixed authentication failing when PVS serial entered via Reconfigure instead of initial setup
- **Smart Lookup**: Code now checks both `entry.options` (reconfigure) and `entry.data` (initial setup) for serial number
- **Impact**: New firmware users can now update serial number via reconfigure without "Authentication required" errors

**Diagnostic Tracking Fixes:**
- **Poll Success Rate Now Accurate**: Fixed order-of-operations bug where diagnostic device was created BEFORE updating success stats
- **Cached Data Counted as Success**: Coordinator now tracks cached data returns as successful polls (coordinator provided data successfully)
- **Field Name Mismatch Fixed**: Changed `last_successful_poll` to `last_success_time` to match display code
- **Result**: Diagnostic entities now show accurate real-time polling statistics (Poll Success Rate, Total Polls, Last Successful Poll, etc.)

**Old Firmware Protection:**
- **60-Second Minimum Enforced**: Old firmware (BUILD < 61840) now automatically enforces 60s minimum polling
- **Hardware Protection**: Prevents dangerous fast polling on legacy firmware that could stress PVS hardware
- **Config Flow Detection**: `_adjust_polling_for_old_firmware()` called after firmware detection in both setup paths
- **User Transparent**: Silently adjusts user input to safe values

**Memory/Flash Monitoring Improvements:**
- **New Sensors for New Firmware**: Added RAM Usage % and Flash Usage % sensors (pypvs only provides percentages, not KB)
- **Percentage-Based Flash Alerts**: New firmware users get flash alerts when usage > 85% (< 15% available) - configurable 0-100%
- **Firmware-Aware Config UI**: Setup shows "MB" for old firmware, "%" for new firmware with appropriate defaults
- **Old Firmware Unchanged**: KB-based monitoring continues working for BUILD < 61840 users
- **Smart Detection**: Integration automatically uses correct metric based on available data

**Data Availability Changes:**
- **New Firmware (BUILD ≥ 61840)**:
  - Memory Used KB: Shows 0 (data unavailable from varserver)
  - Flash Available KB: Shows 0 (data unavailable from varserver)
  - RAM Usage %: Shows actual percentage (0-100%)
  - Flash Usage %: Shows actual percentage (0-100%)
- **Old Firmware (BUILD < 61840)**:
  - Memory Used KB: Shows actual KB values
  - Flash Available KB: Shows actual KB values
  - Percentage sensors: Not created (data unavailable)

### Technical Details

**Files Modified:**
- `__init__.py`:
  - Fixed serial number lookup to check both entry.options and entry.data (line 541-543)
  - Fixed diagnostic stat tracking (lines 588-589, 635-636, 730-748)
  - Changed field name from `last_successful_poll` to `last_success_time` (lines 162, 743)
  - Moved stat tracking before diagnostic device creation (order-of-operations fix)
- `config_flow.py`:
  - Added `_adjust_polling_for_old_firmware()` function (lines 69-82)
  - Called in both setup paths (lines 268, 336)
  - Firmware-aware flash threshold UI: Shows MB/% units based on firmware (lines 412-423, 640-652)
  - Auto-converts old MB values to 85% default for new firmware users
- `pypvs_converter.py`:
  - Added `ram_usage_percent` and `flash_usage_percent` fields (lines 66-67)
  - Set KB values to "0" for new firmware (data unavailable from varserver)
- `health_check.py`:
  - Added percentage-based flash monitoring (lines 390-406)
  - Kept KB-based monitoring for old firmware (lines 408-421)
  - Uses firmware-aware threshold (85% for new, MB for old)
- `sensor.py`:
  - Skip KB sensors when value is "0" (lines 127-130)
  - Prevents creating ghost entities for new firmware users
- `const.py`:
  - Added `PVS_RAM_USAGE_PERCENT` sensor definition (lines 184-192)
  - Added `PVS_FLASH_USAGE_PERCENT` sensor definition (lines 193-201)

### Future Plans

**Old Firmware Support Removal (~2 weeks):**
- Will remove all BUILD < 61840 legacy code (dl_cgi, route checking, VLAN setup)
- Simplifies codebase significantly
- New firmware (varserver/pypvs) will be only supported method
- Users on old firmware should upgrade or freeze on final legacy-supporting version

## [v2025.10.7] - 2025-10-03

### New Firmware Polish & Refinements

**Authentication Experience:**
- **Suppressed pypvs Auth Warnings**: Hidden harmless "Unauthorized access. Retrying login..." messages from logs
- **Reason**: pypvs library retries authentication internally - warnings don't indicate errors
- **Result**: Clean logs, no GitHub issues from confused users seeing retry messages

**Polling Flexibility:**
- **10-Second Minimum Polling**: Reduced from 300 seconds to 10 seconds for new firmware (LocalAPI/varserver)
- **Battery System Protection**: Auto-adjusts to 20-second minimum when battery system detected
- **Configuration UI Updated**: Setup and options flows now show correct "10-3600 seconds" range
- **SunStrong Guidance**: Faster polling safe on new firmware due to improved varserver performance

**Entity Parity Restored:**
- **PVS Diagnostic Entities**: Added missing `dl_skipped_scans`, `dl_scan_time`, `dl_untransmitted` fields
- **Production Meter Amps**: Fixed meter type detection (p/c suffix) - production meters now always include Amps entity
- **Zero-Value Filtering**: Meters only create entities for non-zero fields (matches old dl_cgi behavior exactly)
- **Result**: Entity counts match legacy integration exactly

**Network Flexibility:**
- **Both Ports Supported**: WAN (192.168.1.73) and LAN (172.27.153.1) ports work with new firmware
- **No VLAN Required**: New firmware authentication eliminates need for network isolation
- **WAN Port Recommended**: Gets DHCP address, easier to discover than fixed LAN IP
- **Backward Compatible**: Old firmware still requires LAN port isolation (legacy behavior)

### Technical Details

**pypvs_converter.py Enhancements:**
- **PVS Model Extraction**: Correctly extracts "PVS6" from `hardware_version` field (gateway.model returns "PV-only")
- **Device Naming**: Prepends "PV Supervisor" to match legacy format exactly
- **Meter Type Detection**: Uses model suffix ('p'=production, 'c'=consumption) for field inclusion logic
- **Production Meters**: Always include `i_a` (Amps) if available
- **Consumption Meters**: Include per-leg data (i1_a, i2_a, p1_kw, p2_kw, v1n_v, v2n_v) only if non-zero

**Files Modified:**
- `__init__.py`: Added pypvs.pvs_fcgi logger suppression (line 28)
- `config_flow.py`: Changed hardcoded 300 to MIN_SUNPOWER_UPDATE_INTERVAL (line 224)
- `translations/en.json`: Updated polling interval descriptions to "10-3600 seconds"
- `pypvs_converter.py`: Added PVS diagnostic fields, fixed meter type detection

## [v2025.10.6] - 2025-10-03

### Major Feature: Intelligent Firmware Auto-Detection

**Supervisor/Info Auto-Detection:**
- **Automatic Firmware BUILD Detection**: Integration now queries `/cgi-bin/dl_cgi/supervisor/info` to detect firmware BUILD number
- **Smart Method Selection**: Automatically chooses pypvs (BUILD ≥61840) or legacy dl_cgi (BUILD <61840) based on detected firmware
- **Zero Configuration**: No manual firmware type selection required
- **Safety Fallback**: If LocalAPI (pypvs) fails even on new firmware, automatically falls back to legacy dl_cgi with warning log

**Password Auto-Detection:**
- **Automatic Serial Detection**: Full PVS serial number detected from supervisor/info endpoint
- **Auto-Extract Last 5 Characters**: Password automatically extracted and formatted in UPPERCASE
- **Pre-Fill Password Field**: Setup page 2 pre-fills with auto-detected password (new firmware only)
- **Skip for Old Firmware**: Password step completely skipped when BUILD < 61840 detected
- **Manual Override Available**: Users can still manually enter password if auto-detection fails

### New Firmware Support Enhancement

**pypvs Data Format Converter:**
- **New Module**: Created `pypvs_converter.py` to convert pypvs PVSData objects to legacy dl_cgi format
- **Seamless Integration**: Existing data_processor.py works unchanged for both firmware types
- **Complete Device Support**: Converts PVS gateway, inverters, power meters, and ESS/battery devices
- **Field Mapping**: Maps pypvs model attributes to dl_cgi field names (e.g., `last_report_kw` → `p_kw`)
- **Backward Compatible**: Old firmware path completely unchanged

### Critical Fixes

**Manifest Dependencies:**
- **Fixed**: Removed unused `bcrypt` and `requests` from requirements (inherited from pvs-hass but never used)
- **Fixed**: Added missing `simplejson` dependency (used in sunpower.py but not listed)
- **Kept**: `pypvs` dependency (correct - used for new firmware)
- **Note**: `aiohttp` automatically installed as pypvs dependency

**Authentication Routing:**
- **Fixed**: Old firmware (BUILD <61840) now gets `auth_password=None` instead of password value
- **Fixed**: Password only used when `uses_pypvs=True` to prevent auth errors on old firmware
- **Fixed**: Uppercase transformation for password to match serial format (e.g., "W3193" not "w3193")

### Diagnostic Improvements

**Dependency Logging:**
- **Added**: Startup logging of pypvs version and installation path for troubleshooting
- **Added**: aiohttp and simplejson version logging
- **Format**: Clear log messages show exact package versions and file locations

**Config Flow Logging:**
- **Enhanced**: Detailed firmware detection logs show BUILD number, method selected, serial, and password
- **Enhanced**: Fallback attempts logged with clear success/failure indicators
- **Enhanced**: Uses indicators (checkmark/X/warning) in logs for quick scanning

### Security & Stability

**Buggy Firmware Protection:**
- **Safety Net**: If pypvs fails validation on BUILD ≥61840, automatically tries legacy dl_cgi as fallback
- **SunStrong Issue Mitigation**: Handles known LocalAPI stability issues in some firmware versions (GitHub issue #7)
- **Graceful Degradation**: Integration stays functional even if new LocalAPI implementation has bugs
- **Detailed Error Messages**: Both methods' errors logged if both fail

**⚠️ Testing Status Update:**
- **Old Firmware (BUILD <61840)**: Fully tested on BUILD 61839 production system
- **New Firmware (BUILD ≥61840)**: COMPLETELY UNTESTED - awaiting user testing with additional safety fallbacks
- **Unknown Success Rate**: May work better than SunStrong's integration (which has reported issues) due to fallback mechanisms, but this is untested speculation

### Documentation Updates

**README.md:**
- Updated firmware compatibility section with BUILD threshold (61840) clearly stated
- Added password auto-detection details and uppercase format requirement
- Updated setup process to reflect 3-page flow with auto-detection
- Clarified authentication is automatic for both firmware types

**CLAUDE.md:**
- Added new firmware testing status with BUILD threshold details
- Documented supervisor/info endpoint and auto-detection logic
- Added pypvs_converter.py to architecture documentation

### Architecture Improvements

**Code Organization:**
- **Modular Design**: pypvs converter isolated in separate 140-line file (keeps data_processor.py clean)
- **Single Conversion Point**: All pypvs→legacy conversion happens in one function
- **No Existing Code Changes**: data_processor.py, battery_handler.py, health_check.py unchanged
- **Clean Imports**: Only 2 lines added to __init__.py (import and usage)

## [v2025.10.6] - 2025-10-02

### Major Architecture Change: pypvs Library Integration
- **Replaced Custom Varserver**: Removed custom `varserver.py` implementation in favor of official `pypvs` library from SunStrong
- **Guaranteed New Firmware Compatibility**: Now uses exact same authentication and communication code as proven working SunStrong integration
- **Automatic Library Installation**: Home Assistant automatically installs pypvs library - zero manual work for users
- **Two-Step Configuration**: Configuration flow now matches SunStrong pattern - validate first, then collect password
- **Dual-Mode Support**: Automatically detects firmware version during setup and uses appropriate method

### Critical Bug Fixes
- **Flash Memory Alerts Fixed**: Corrected three bugs preventing flash memory warnings from triggering
  - Fixed config key mismatch (`flash_memory_threshold` vs `flash_memory_threshold_mb`)
  - Fixed units conversion (PVS reports KB, threshold is MB - now converts correctly)
  - Fixed health checks skipped on cached data (now runs on both fresh and cached data)
- **Notification Formatting**: Cleaned up flash memory alert decimal places (was 57.541015625MB, now 57.5MB)

### Backward Compatibility
- **Old Firmware Fully Supported**: Legacy dl_cgi method preserved for firmware < 61840
- **Automatic Fallback**: Config validation tries pypvs first (new firmware), automatically falls back to dl_cgi (old firmware)
- **Zero Breaking Changes**: Existing installations continue working unchanged

### For New Firmware Users (61840+)
- ⚠️ **COMPLETELY UNTESTED**: Built from SunStrong's proven code but not yet tested on actual new firmware
- **Architecture Match**: Uses exact same pypvs library and patterns as working SunStrong integration
- **Beta Testers Needed**: If you have new firmware, please test and report results

## [v2025.10.5] - 2025-10-01

### New Firmware Support (61840+)
- **Varserver Support**: Added full varserver (FCGI) support for firmware 61840+ with automatic fallback to dl_cgi for older firmware
- **Cookie-Based Authentication**: Implemented session cookie authentication matching SunStrong's pypvs library
- **DeviceList via Varserver**: Efficient device data fetching from varserver with backward compatibility conversion

### Critical Authentication Fixes
- **Lowercase "basic" Header**: Fixed auth header to use lowercase "basic" per pypvs/RFC standard (was uppercase "Basic")
- **UTF-8 Encoding**: Changed from ASCII to UTF-8 encoding for authentication credentials
- **Cookie Jar Clearing**: Applied pypvs PR#7 fix to prevent aiohttp cookie caching interference
- **Required PVS Serial**: PVS serial number now required for all installations (firmware 61840+ requires authentication)

### Performance Improvements
- **Fast Varserver Probe**: Reduced varserver capability detection timeout from 120s to 10s to prevent startup delays
- **Skip First Health Check**: Health check now skipped on first poll after HA restart to prevent false backoff

### Bug Fixes
- **Startup Polling**: Fixed health check failure on first poll after restart causing 1-minute delay
- **Varserver Timeout**: Prevented long varserver probe from blocking integration startup on old firmware

## [v2025.10.7] - 2025-10-04

### Code Quality Improvements
- **Enhanced Error Logging**: Added HTTP status codes and response bodies to all PVS communication errors for better troubleshooting
- **Refactored Error Handling**: Broke down 104-line try-catch block into 7 focused error handling steps for easier debugging
- **Improved Documentation**: Added comprehensive docstrings to key functions and classes
- **Reduced Log Noise**: Changed email notification success messages from WARNING to DEBUG level

### Bug Fixes
- **Fixed Polling Failure Rate**: Corrected regression where `None` from health checks was treated as error instead of normal cache fallback
- **Eliminated False Notifications**: Removed spurious "PVS polling returned no data" errors during normal backoff periods
- **Fixed State Class Warning**: Changed communication_errors sensor from `TOTAL_INCREASING` to `TOTAL` to handle PVS counter resets
- **Increased Health Check Timeout**: Changed from 2s to 5s to improve reliability on slower networks

## [v2025.9.9] - 2025-09-29

###  Major Architecture Simplification
- **Simplified Polling System**: Removed complex day/night/elevation-based polling variations in favor of consistent 24/7 operation
- **Streamlined Config Flow**: Reduced from 3-page configuration to 2-page setup, removing unused elevation settings
- **Eliminated Solar Tracking**: Removed sunrise/sunset elevation controls
- **Unified Polling Logic**: Single polling interval for all conditions, dramatically simplifying codebase maintenance
- **Legacy Code Removal**: Eliminated hundreds of lines of complex conditional logic for cleaner, more reliable operation

###  Critical Bug Fix: Inverter Failure Notification Flood
- **Root Cause**: Code simplification accidentally removed nighttime dormancy understanding, causing all 30 inverters to trigger false failures
- **24-Hour Persistent Error Tracking**: Revolutionary approach that only alerts after 24+ hours of continuous problems
- **Eliminated False Positives**: Fixed critical regression where normal STATE="error" during inverter dormancy triggered 30+ notifications nightly
- **Smart Recovery Detection**: Automatic notifications when persistent issues resolve after extended periods
- **Batched Notifications**: Multiple inverter issues now grouped into single notification instead of 20+ separate emails
- **Gmail Rate Limit Protection**: Prevents overwhelming email services with notification floods that could lock accounts

###  Enhanced Varserver Migration Support (Future Firmware 61840+)
- **Complete Compatibility Layer**: Full varserver support for upcoming SunPower firmware migration
- **Minimal Dependencies**: Custom lightweight varserver wrapper avoids external library dependencies
- **Automatic Detection**: Seamlessly detects and enables varserver capabilities when firmware supports it
- **Zero Breaking Changes**: Maintains 100% backwards compatibility with existing dl_cgi endpoints
- **Battery System Enhancement**: Modern ESS data processing via authenticated varserver endpoints
- **FCGI Authentication**: Full support for ssm_owner + PVS serial authentication scheme

### 🔍 Restored Original Failure Detection Logic
- **Presence-Based Detection**: Returned to original github_staging logic of detecting missing inverters vs state changes
- **Context-Aware Monitoring**: Fixed regression that confused normal operational cycles with equipment failures
- **Eliminated State-Based Failures**: Stopped treating present inverters with STATE="error" as failed (normal at night)
- **Persistent Issue Focus**: Only genuine hardware problems that persist across multiple day/night cycles trigger alerts

## [v2025.9.8] - 2025-09-27

### New Feature: Email Notifications for Critical Alerts
- **Critical Alert Email System**: Send email notifications for critical hardware alerts alongside mobile notifications
- **Auto-Detection**: Automatically detects available email notification services (Gmail, SMTP, etc.)
- **Custom Recipients**: Optional email recipient override for dedicated notification accounts
- **Critical Alerts Only**: Emails sent only for essential alerts (PVS offline, inverter failures, flash memory critical)
- **Service Integration**: Works with any Home Assistant notify service (Gmail, Outlook, SMTP, etc.)
- **Clean Configuration**: Simply select email service to enable - no confusing toggles

### Critical Alerts That Trigger Emails
- ⚠️ **Flash Memory Critical**: When PVS storage drops below threshold
- 🔴 **PVS Offline**: System connectivity failures
- ⚠️ **Inverter Failures**: Individual inverter offline detection
- 🔑 **Authentication Errors**: PVS6 firmware authentication issues
- 🔧 **Hardware Issues**: Critical system protection alerts

## [v2025.9.7] - 2025-09-26

### ⚠️ Critical Bug Fixes
- **Fixed Config Flow Blocker**: Gateway IP field was incorrectly marked as required, preventing users from completing setup. Now properly optional for VLAN users only.
- **Battery System Serial Number Fix**: Completely resolved the critical bug where battery systems would show only "1 entity" instead of full sensor data. Fixed the serial number mismatch issue between DeviceList and ESS endpoints that was causing silent failures.

### New Feature: PVS6 Authentication Support
- **Future-Ready Authentication**: Prepared for upcoming SunPower firmware 61840+ that will require authentication
- **PVS Serial (Password) Field**: Added configuration field for last 5 characters of PVS serial number
- **Automatic Fallback Logic**: Tries unauthenticated first, then uses Basic Auth if needed (backward compatible)
- **Battery System Coverage**: Authentication applies to both main device polling and battery system endpoints
- **Zero Impact**: Works perfectly with current firmware, ready when authentication becomes mandatory

### PVS Serial Number Location
- **Physical Label**: Remove PVS cover to find serial number on device label
- **SunPower App**: Available under Profile tab → System Info
- **Config Flow**: Enter last 5 characters only (e.g., if serial is "ABC123XYZ78901", enter "78901")

### Technical Improvements
- **HTTP Basic Authentication**: Username "ssm_owner", password is last 5 chars of PVS serial
- **Smart Authentication Flow**: Attempts connection without auth first, adds auth on 401/403 responses
- **Comprehensive Coverage**: Both `/cgi-bin/dl_cgi?Command=DeviceList` and `/cgi-bin/dl_cgi/energy-storage-system/status` endpoints
- **Enhanced Error Messages**: Clear feedback when authentication fails or PVS serial needed
- **Robust Battery Handler**: Complete rewrite of battery data processing with defensive programming, comprehensive error handling, and detailed logging
- **Virtual Device Creation**: Creates operational battery devices from ESS data when physical device serials don't match

---

## [v2025.9.5] - 2025-09-24

###  Critical Bug Fixes
- **Fixed Battery System Regression**: Restored ESS endpoint polling that was missing from krbaker's original version
  - Battery systems now get proper sensor entities instead of sparse "1 entity" devices
  - Fixed device type mapping issues causing battery conversion failures ("Battery" vs "ESS BMS" types)
  - Added robust error handling to prevent integration crashes during ESS endpoint failures
  - Enhanced debug logging to diagnose ESS endpoint accessibility issues
  - Integration now works exactly like krbaker's version but with better error handling

###  Technical Improvements
- **Dual-endpoint polling**: Restored `/cgi-bin/dl_cgi/energy-storage-system/status` endpoint for detailed battery data
- **Enhanced sensor definitions**: Support for all battery device type variations
- **Comprehensive error handling**: ESS endpoint failures won't break entire integration
- **Debug diagnostics**: Enhanced logging for troubleshooting battery system issues

---

## [v2025.9.4] - 2025-09-23

###  Bug Fixes
- **Fixed Battery System Regression**: Restored ESS endpoint polling that was missing from krbaker's original version
  - Battery systems now get proper sensor entities instead of sparse "1 entity" devices
  - Added graceful fallback when ESS endpoint fails - basic sensors still created from PVS data
  - Battery devices show appropriate state information even during hardware error conditions

---

## [v2025.9.3] - Released

> **Note**: v2025.9.2 was released but had buggy day/night transition behavior (stuck in wrong polling modes). Rolled back to stable v2025.8.26 and rebuilt the features properly with comprehensive testing.

### 🆕 Major Features
- **Dynamic Day/Night Polling**: Complete redesign of polling interval management
  - **Daytime Polling Interval**: 300-3600 seconds for solar production monitoring
  - **Nighttime Polling Interval**: 0 (disabled) or 300-3600 seconds for consumption tracking
  - **Real-time Interval Switching**: Coordinator dynamically adjusts based on sun elevation
  - **Perfect for consumption monitoring** when solar panels aren't producing

### ⚠️ BREAKING CHANGES
- **Removed "Battery System" Toggle**: Replaced with automatic battery detection + separate nighttime interval
- **Automatic Migration**: Existing configurations are automatically updated on restart
  - `has_battery_system: true` → `nighttime_polling_interval: <same_as_daytime>`
  - `has_battery_system: false` → `nighttime_polling_interval: 0` (disabled)

### 🔧 Technical Improvements
- **Automatic Battery Detection**: Batteries detected from actual PVS device data, no manual toggle needed
- **Dynamic Coordinator Interval**: Home Assistant coordinator itself changes intervals in real-time
- **Enhanced Config Validation**: Prevents dangerous intervals (<300s) that could harm PVS hardware
- **Smart Battery Logic**: Battery systems use appropriate day/night intervals while maintaining 24/7 monitoring

### 🐛 Bug Fixes
- **Fixed Battery System Regression**: Restored ESS endpoint polling that was missing from krbaker's original version
  - Battery systems now get proper sensor entities instead of sparse "1 entity" devices
  - Added graceful fallback when ESS endpoint fails - basic sensors still created from PVS data
  - Battery devices show appropriate state information even during hardware error conditions
- **Fixed Battery Interval Logic**: Battery systems now properly use day/night intervals instead of always using daytime
- **Fixed Virtual Production Meter**: Removed erroneous "KWh To Home" sensor that always showed 0
- **Fixed Config Validation**: Nighttime intervals properly validated (0 or ≥300 seconds)
- **Fixed Battery Auto-Detection**: Tuple unpacking bug that caused false battery detection

### 🎨 Enhanced Debugging
- **Restored Coordinator Diagnostics**: Shows current/required intervals, mode, and elevation with precise timestamps
- **Improved Polling Notifications**: Correctly shows "Daytime/Nighttime/Battery" polling status
- **Enhanced Cache Notifications**: Shows current interval setting when using cached data
- **Better Mode Detection**: Clear differentiation between day, night, battery, and disabled modes

## [v2025.9.2] - 2025-01-15 [REMOVED]

> **Status**: This version was released but had buggy day/night polling transitions (would get stuck in wrong modes). Rolled back to v2025.8.26. All features rebuilt and working correctly in v2025.9.3.

## [v2025.9.1 - 09-13-2025]

### Bug Fixes
- **Virtual Production Meter**: Removed erroneous "KWh to Home" sensor that always showed 0
  - Virtual meters aggregate inverter data and cannot measure consumption direction
  - Reduces sensor clutter and user confusion
  - Real consumption meters still provide accurate bidirectional data

### User Interface Improvements
- **Enhanced Config Flow**: Added clear recommendations for naming options on setup page 2
  - "Use Descriptive Names" now shows "***Strongly recommended***" with improved formatting
  - "Use Product Names" now shows "***Not recommended***" with improved formatting
  
## [v2025.8.26] - 2025-08-29

### Critical Fixes
- **Small System Support**: Reduced minimum device requirement from 10 to 3 devices during setup
- **Proxy Compatibility**: Fixed TCP health checks for reverse proxy setups with custom ports
- **Windows Cache Files**: Fixed cache file creation when using host addresses with ports

### Impact
- Small solar systems (condos, townhomes, EV charging) can now complete setup
- Reverse proxy configurations work without manual intervention
- Cross-platform compatibility improved

## [v2025.8.25] - 2025-08-25

### Critical Fixes
- **Route Repair Retry Logic**: Fixed automatic recovery after route repair - integration now properly retries polling immediately after successful route restoration
- **Enhanced Logging**: Clear messages when route repair triggers automatic retry for better troubleshooting
- **Complete Automation**: No manual reload required after route failures - full hands-off recovery

### Code Maintenance
- **Removed Duplicate Battery Handler Functions**: Eliminated 100+ lines of redundant fallback code (`convert_ess_data_fallback()`, `get_battery_configuration_fallback()`, etc.)
- **Streamlined Battery Support**: Consolidated battery detection logic for better maintainability
- **Improved Code Organization**: Cleaner, more focused codebase structure

### Reliability Improvements
- **Bulletproof Route Handling**: Complete automatic detection, repair, and recovery sequence
- **Faster Recovery Times**: Route repair now triggers immediate polling retry instead of waiting for next cycle
- **Better Error Handling**: Enhanced status tracking for route repair operations
- **System Stability**: Reduced code complexity and memory overhead

## [v2025.9.3] - 2025-09-19

### Code Organization
- **Internal Refactoring**: Moved hardware monitoring functions from `__init__.py` to `health_check.py` for better code organization
- **Flash Memory Monitoring**: `check_flash_memory_level()` now properly located in health check module
- **Firmware Tracking**: `check_firmware_upgrade()` moved to health check module alongside other hardware monitoring
- **Diagnostic Stats**: `update_diagnostic_stats()` relocated to health check module for logical grouping
- **Maintainability**: Reduced `__init__.py` complexity by ~97 lines while preserving all functionality
- **No User Impact**: Internal reorganization only - all features work identically

### Major Features
- **Flash Memory Monitoring**: Critical alerts when PVS flash memory drops below configurable threshold (default: disabled, set MB value to enable)
- **Hardware Protection**: Prevents PVS failures by alerting before flash memory fills up completely
- **Smart Alert Logic**: Daily alert frequency with 5MB escalation (immediate alert if memory drops 5MB+ since last notification)
- **Existing Sensor Integration**: Uses existing "Flash Available" sensor data (KB) with threshold comparison in MB
- **Critical Alert System**: Flash memory alerts sent to both UI notifications and mobile devices (if enabled)
- **Recovery Detection**: Automatic alert reset when memory rises above threshold + 5MB buffer

### Bug Fixes
- **Cache Filename Persistence**: Fixed cache files using integration ID - now uses PVS IP address for consistent filenames across integration reinstalls
- **Route Repairs Diagnostic Sensor**: Fixed "Unavailable" status by correcting config data lookup (route_check_enabled stored in entry.data, not entry.options)
- **Config Flow UI Cleanup**: Removed redundant mobile notifications toggle - mobile device dropdown selection now controls alert sending (select device = enabled, "Disabled" = off)
- **Route Checking Simplification**: Removed separate route checking toggle - now controlled by Gateway IP field (empty = disabled, valid IP = enabled)
- **Config Page Organization**: Moved flash memory threshold to top of notifications page for better field spacing and visual flow
- **Config Flow Text Display**: Fixed missing text and labels on config flow pages 2 & 3 (Solar Configuration and Notifications)
- **Config Flow Organization**: Moved route checking options from Notifications page to Basic Setup page for better logical grouping
- **Translation Coverage**: Added complete translation entries for `solar` and `notifications` config flow steps

## [v2025.8.22] - 2025-08-16

### Bug Fixes
- **Diagnostic Sensor Display**: "Last Successful Poll" now shows timestamp with date (e.g., "14:29 08-16-25") for easy comparison with current time
- **Sensor Name Clarity**: Updated "Consecutive Failures" to "Consecutive Poll Failures" for better clarity

### Documentation
- **Configuration Table**: Added missing config options (Use Descriptive Names, Use Product Names, Replace Status Notifications)
- **Updated Screenshots**: Refreshed config page images to match current UI
- **Troubleshooting Guide**: Added poll success rate expectations section (90-95% normal)

## [v2025.8.21] - 2025-08-15

### Documentation Improvements
- **Energy Dashboard Screenshots Restored**: Added back missing production.png, consumption.png, and solar_panel_setup.png with setup guidance
- **Polling Range Display**: Enhanced config interface to clearly show "300-3600 seconds" range in help text
- **Professional Presentation**: Moved range info from unit field to description text for cleaner appearance
- **GitHub Sponsors Support**: Added sponsorship integration for community support

## [v2025.8.20] - 2025-08-14

### Bug Fixes
- **HACS Version Compatibility**: Fixed version format mismatch between Git tags and manifest for proper auto-notifications
- **Python Deployment Script**: Enhanced version parsing to handle both "v2025.8.x" and "2025.8.x" formats

## [v2025.8.18] - 2025-08-14

### Bug Fixes
- **Fixed diagnostic sensor updates**: "Last Successful Poll" sensor now properly shows real-time updates with human-readable formatting ("2m 30s ago" instead of raw seconds)
- **Improved diagnostic data flow**: Diagnostic statistics now update correctly during polling cycles
- **Enhanced error handling**: Better fallback behavior for diagnostic sensors during startup

### UI Improvements  
- **Cleaner diagnostic names**: Removed redundant "SunPower" prefix from all diagnostic sensor names for better dashboard readability
- **Professional presentation**: Streamlined sensor titles (e.g., "Poll Success Rate" instead of "SunPower Poll Success Rate")

### Technical Improvements
- **Real-time formatting**: Diagnostic time values now use the same human-readable format as notifications
- **Better data validation**: Enhanced diagnostic sensor value handling with proper null checks
- **Consistent naming**: All diagnostic sensors follow clean, professional naming conventions

## [v2025.8.17] - 2025-08-13

### Major Features
- **Entity Naming Compatibility**: Fixed energy dashboard entity naming to show proper inverter identification
- **Documentation**: Enhanced README
- **Config Flow Improvements**: Added naming options to Basic Settings page with backward compatibility

### Bug Fixes
- **Config Flow Submit Button**: Fixed missing variable definitions preventing successful configuration
- **Naming Options**: Restored `use_descriptive_names` and `use_product_names` functionality
- **Energy Dashboard**: Now shows proper "Inverter E001221370442207 Lifetime Power" format

## [v2025.8.7] - 2025-08-07

### Major Features
- **Sunrise/Sunset Elevation Split**: Separate thresholds for morning and evening optimization
- **Panel Orientation Support**: Perfect for east/west-facing panel installations
- **UI Reorganization**: Sun elevation moved to basic setup, cleaner advanced options
- **Enhanced Notifications**: Shows which threshold is active (sunrise/sunset/night coverage)
- **Smart Time Logic**: Morning uses sunrise threshold, evening uses sunset threshold
- **Migration Support**: Auto-converts old single elevation to dual thresholds

## [v2025.7.31] - 2025-07-31

### Major Features
- **Human-Readable Time Display**: All notifications show user-friendly time formats
- **Automatic Route Setup/Repair**: Detects and fixes lost network routes for VLAN setups
- **Configurable Gateway IP**: Route repair works with any network topology
- **Enhanced Diagnostics**: 7 sensors with improved time display formatting
- **Context-Aware Alerts**: Route-specific notifications distinguish network vs PVS issues
- **Production Tested**: Extensive validation on real VLAN networking scenarios

### Technical Improvements
- **Diagnostic Dashboard**: 7 new sensors tracking integration reliability and performance
- **MPPT Sensor Bug Fixed**: Individual MPPT sensors now show real power values instead of "Unknown"
- **50% Code Reduction**: const.py optimized, battery code separated for better organization
- **Faster Loading**: Solar-only systems load significantly less code
- **Better Architecture**: Logical separation by functionality, improved maintainability

## [v2025.7.26] - 2025-07-26

### Initial Enhanced Release
- **Mobile Notification System**: Direct alerts to your phone with smart fallback
- **Inverter Health Monitoring**: Individual inverter tracking with failure detection
- **Intelligent Solar Optimization**: Sun elevation-based polling with configurable thresholds
- **Multi-Channel Notifications**: Six separate notification streams with smart management
- **Advanced PVS Protection**: Comprehensive health monitoring with TCP-based detection
- **Production Stability**: Extended real-world testing and validation
- **Enhanced Configuration**: Advanced options with user-friendly interface
- **Modular Architecture**: Clean separation of concerns into focused modules

### Based on Original Work
This enhanced version builds upon [@krbaker's original integration](https://github.com/krbaker/hass-sunpower) with significant reliability and usability improvements while maintaining full compatibility with existing installations.
