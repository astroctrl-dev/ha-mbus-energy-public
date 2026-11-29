# M-Bus T230 energy metering 2.1.0

- Signed power is handled per measurement record. Valid values remain available even if another record in the telegram is invalid.
- Optional hour counters for meter operation, water flow and time without measurement are displayed separately when provided by the meter.
- Manual meter clock synchronization can be enabled in Configuration. A separate automatic clock check runs once after the first valid normal reading at app startup or when a new meter is selected. Automatic writing requires previously verified manual synchronization and a bounded time deviation. Both options are disabled by default.
- After manual retrieval, 24 historical cumulative kWh readings and 23 differences are displayed as diagnostics in Home Assistant. Historical values are not fed into HA Energy as today's consumption.
- Historical dates may be marked **derived** on the first day of the month when the clock reference has been verified. The timestamp is not read from the history frame. A 15-minute quarantine applies after month rollover.
- On new installations, sortable historical names and entity IDs with positions 01–24 are suggested. Existing entity IDs are preserved.
- The app prioritizes the first regular reading before the automatic clock check. The default normal polling interval is 120 seconds.

Install or update from https://github.com/astroctrl-dev/ha-mbus-energy-public. Back up app data and settings before Update. See INSTALLASJON.md and mbus_probe/DOCS.md for configuration, rollback and date derivation.

Public offline tests and Docker build passed. Verify physical connection, fresh measurements and any clock options in your own installation.
