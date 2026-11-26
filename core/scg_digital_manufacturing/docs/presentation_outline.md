# Presentation outline (maximum 10 slides)

1. **Problem & objective** — fragmented machine data; monitor 3 Injection Molding machines and establish a scalable pattern for 200.
2. **Scope & assumptions** — simulator, REST ingestion, PostgreSQL, dashboard, history, Job Number traceability, alarm and offline detection.
3. **Architecture** — simulator/edge adapter → REST API → validation/service → PostgreSQL → dashboard API → browser.
4. **Data model** — Machines, Production Jobs, Telemetry, Alarms; explain relationships and machine/time index.
5. **Machine connectivity** — demo simulator now; production uses read-only OPC UA/Modbus adapters and edge gateway; MQTT for scalable telemetry transport.
6. **Dashboard** — current status, quantities, cycle time, active alarms and last-seen time.
7. **Traceability & history** — filter telemetry by machine/time; search Job Number to retrieve product, mold, recipe, quantities and alarms.
8. **Reliability & security** — heartbeat/offline detection, validation, logs, OT/IT segmentation, TLS, RBAC and audit.
9. **Scale to 200 machines** — edge buffering, MQTT broker, horizontally scaled consumers/API, PostgreSQL partitioning/retention, monitoring.
10. **Live demo & next steps** — RUN → ALARM → OFFLINE → history → Job Search; next phase: real machine pilot, MES integration, authentication and backup/restore testing.
