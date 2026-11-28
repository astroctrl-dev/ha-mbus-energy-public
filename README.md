# M-Bus T230 energy metering for Home Assistant

Read Landis+Gyr ULTRAHEAT T230 energy meters over wired M-Bus and publish energy, power, volume, flow, temperatures and diagnostics through MQTT Discovery.

## Current stable version: v3.1.0

Unified read-only instrument search with Standard and optional Fast scan, persistent historical address map with timestamp, independent enabled-instrument outline and recovery-only diagnostic UI. Registered instruments are checked last. Historical results cannot authorize Add or Resume. No response does not prove an address is free.

The application is unchanged from the independently reviewed beta.2 runtime, which passed 620 automated development tests. Single-meter operator acceptance was reported; individual restart checkpoints were not separately documented. Physical multi-meter collision behavior remains unverified. Back up before updating. See the [changelog](mbus_probe/CHANGELOG.md) for details and [previous stable v3.0.0](https://github.com/astroctrl-dev/ha-mbus-energy-public/releases/tag/v3.0.0) for rollback, subject to safety-state checks.

## Stable v3.0.0

- Primary-address discovery, optional Fast scan and read-only destination checks.
- Physical primary-address changes and new experimental secondary-address diagnostics are disabled.
- Controlled recovery of existing experimental diagnostic markers through verified primary communication.
- Established historical readings, extended monthly archives, active diagnostics and optional clock synchronization remain supported.

The candidate passed 590 automated tests, container build and runtime import checks, and independent software review. Physical recovery of a pending beta diagnostic and complete physical MQTT acceptance remain unverified.

## Installation

Add https://github.com/astroctrl-dev/ha-mbus-energy-public to the Home Assistant app store repositories. Install **M-Bus T230 energimåling**, configure the documented serial port and MQTT connection, start the app and discover the meter in the web UI.

Back up app data and settings before updating. Do not uninstall, manually remove safety markers or downgrade an unresolved diagnostic session. Use the controlled recovery procedure described in the application documentation.

## Documentation

- [Installation, updates and rollback](INSTALLASJON.md)
- [Application documentation](mbus_probe/README.md)
- [Changelog](mbus_probe/CHANGELOG.md)

Use only one master/application on the adapter. A silent search response is not proof of address availability. Fast scan remains experimental at 2400 baud.
