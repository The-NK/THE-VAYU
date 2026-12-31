# Telemetry

This build collects no optional telemetry. There is no remote analytics endpoint and no retained telemetry record.

`GET /telemetry` reports `enabled` false and `sent` false. `PUT /telemetry` with `enabled` false records the opt-out. Enabling telemetry returns 409 `telemetry_not_implemented` because no optional telemetry pathway is implemented.

Retention: none. Disabling memory or deleting local state does not need a separate telemetry purge, because no optional telemetry is stored.
