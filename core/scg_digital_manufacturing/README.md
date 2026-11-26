# Production Monitoring Prototype — Digital Manufacturing

A runnable interview-assignment prototype for monitoring three Injection Molding machines. It demonstrates machine telemetry ingestion, persistence, live status, historical process data, alarm handling, and Job Number traceability.

Presentation deck: `SCG_Interview_Presentation.pptx` (10 slides). Architecture diagram: `docs/architecture.svg`. Thai quick-start: `START_HERE_TH.md`.

## 1. Technology choices

| Layer | Technology | Reason |
|---|---|---|
| Machine simulator | Python + Requests | Quick to adapt machine behavior and payloads; matches the candidate's Python/integration experience. |
| Backend/API | Python FastAPI | Typed request validation, REST endpoints, automatic OpenAPI documentation. |
| Database | PostgreSQL 16 | Relational model, indexes, concurrent access, and a practical path to production scale. |
| Dashboard | HTML/CSS/JavaScript | Lightweight browser UI; keeps the prototype focused on data flow and functionality. |
| Runtime | Docker Compose | Reproducible API + database environment. |

## 2. Run with Docker

Requirements: Docker Desktop with Docker Compose.

```bash
docker compose up --build
```

Open:
- Dashboard: http://localhost:8000
- API documentation: http://localhost:8000/docs
- Health check: http://localhost:8000/health

In a second terminal, install simulator dependency and start three simulated machines:

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install requests
python simulator/simulator.py
```

The simulator sends data every 2 seconds. It periodically changes machines to STOP and ALARM. The dashboard derives OFFLINE when no telemetry has arrived for more than 15 seconds.

### Demo an OFFLINE machine

```bash
python simulator/simulator.py --offline-machine IMM-003 --offline-after 5
```

IMM-003 stops sending telemetry after five cycles. Wait longer than 15 seconds to see OFFLINE.

### Local run without Docker (SQLite)

```bash
python -m venv .venv
# activate the environment
pip install -r requirements.txt
uvicorn app.main:app --reload
```

In another terminal:

```bash
pip install requests
python simulator/simulator.py
```

SQLite is used automatically when `DATABASE_URL` is not set. For PostgreSQL, set `DATABASE_URL` before starting the API.

## 3. Functional coverage

| Requirement in assignment | Implementation |
|---|---|
| Simulator for at least 3 machines | `simulator/simulator.py` creates IMM-001/002/003. |
| Periodic machine data | Configurable `--interval`; default 2 seconds. |
| RUN / STOP / ALARM | Simulator emits all three states. |
| OFFLINE | Backend computes OFFLINE from last telemetry timestamp; it is not a machine-reported status. |
| Backend validation and database | `POST /api/v1/telemetry`; Pydantic validation and SQLAlchemy persistence. |
| Dashboard | Machine state, Job Number, Product, Cycle Time, quantities, alarms, last-seen time. |
| Historical data | `GET /api/v1/history` with machine and optional time range. |
| Job Number search | `GET /api/v1/jobs/{job_number}` returns machine, product, mold, recipe, quantities and alarms. |
| Alarm history | `GET /api/v1/alarms?active_only=false`; active alarms by default. |
| Basic logging | API logs accepted telemetry and startup events. |

## 4. Data model

- `machines`: machine master data and enabled flag.
- `production_jobs`: Job Number, Product Code, Mold ID, Recipe ID and accumulated quantities.
- `machine_telemetry`: time-series process and production snapshots.
- `alarms`: alarm code/message, timestamp, active/cleared state.

Relationships: one machine has many production jobs, telemetry records and alarms. A Job Number is indexed for traceability. Telemetry has a composite index on `(machine_id, timestamp)` for machine/time-window history queries.

## 5. API summary

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service health |
| POST | `/api/v1/telemetry` | Receive and validate machine data |
| GET | `/api/v1/machines` | Latest machine states and derived OFFLINE status |
| GET | `/api/v1/summary` | KPI counts and quantities |
| GET | `/api/v1/history?machine_id=IMM-001&limit=200` | Historical telemetry; optional `start` and `end` ISO timestamps |
| GET | `/api/v1/alarms?active_only=false` | Alarm history |
| GET | `/api/v1/jobs/JOB-001` | Job traceability search (partial match supported) |
| POST | `/api/v1/alarms/{id}/acknowledge` | Acknowledge/clear an alarm in the prototype |

### Example telemetry payload

```json
{
  "machine_id": "IMM-001",
  "timestamp": "2026-11-23T09:00:00+00:00",
  "machine_status": "RUN",
  "cycle_time": 26.5,
  "shot_count": 125,
  "injection_pressure": 95.2,
  "barrel_temperature": 198.4,
  "job_number": "JOB-001-261123",
  "product_code": "PVC-ELBOW-20",
  "mold_id": "MOLD-ELB-020",
  "recipe_id": "RCP-PVC-01",
  "good_quantity": 240,
  "reject_quantity": 3,
  "alarm_code": null,
  "alarm_message": null
}
```

## 6. Assumptions and limitations

1. The simulator represents a machine adapter. Real machines would connect through a vendor-supported gateway/driver (e.g. OPC UA, Modbus TCP, or a PLC protocol) rather than running this simulator on the machine controller.
2. The prototype sends snapshots by REST. For high-frequency or large-scale telemetry, use an edge gateway and MQTT broker, buffer locally during WAN/network interruption, and batch/stream data into the platform.
3. OFFLINE threshold is 15 seconds for a 2-second demo interval. Production threshold must be configurable per machine and based on its expected reporting interval.
4. Demo quantities are cumulative per active Job Number. A production system needs explicit job start/end events and shift/lot reconciliation with MES/ERP.
5. Alarm auto-clear is simplified: a non-ALARM telemetry event clears active alarms for that machine. Production logic should use alarm lifecycle/event IDs and operator acknowledgement separately.
6. Prototype has no user authentication, role-based access control, TLS termination, audit trail, HA, or disaster-recovery automation. These are required before production use.
7. Database schema is created automatically for demo convenience. Production deployment should use versioned migrations (e.g. Alembic), retention/partitioning, backup verification, and monitoring.

## 7. Production architecture and scale to 200 machines

- Keep OT and IT networks segmented. Place an industrial DMZ/edge gateway between machine VLANs and the enterprise application network; do not expose PLCs directly to the corporate LAN or Internet.
- Read machine data through approved read-only interfaces. Use OPC UA where supported; use protocol-specific adapters for legacy controllers. Normalize vendor-specific tags into a canonical machine payload.
- Edge gateway buffers data locally and publishes to an MQTT broker using TLS and per-device certificates. Backend consumers validate and persist telemetry.
- Scale API workers horizontally; use a message broker/queue to absorb bursts and decouple ingestion from database writes. Add time-series partitioning by date and indexes on machine/time.
- Use SSO/OIDC and RBAC (Operator, Engineer, Supervisor, Admin); enforce least privilege and audit configuration changes.
- Back up PostgreSQL with scheduled base backups + WAL/PITR, encrypt backups, store a second copy off-site, and perform restore tests.
- Monitor API health, ingestion lag, broker queue depth, database capacity, and missing telemetry. Define alert thresholds and an incident runbook.

## 8. Live demo script (5–7 minutes)

1. Start Docker Compose and open the dashboard.
2. Start simulator; show IMM-001/002/003 changing status and quantities increasing.
3. Wait for simulator's periodic ALARM event; show active alarm.
4. Stop the simulator or run with `--offline-machine IMM-003 --offline-after 5`; wait >15 seconds and show OFFLINE.
5. Select IMM-001 in Historical Data and query the timeline.
6. Copy a displayed Job Number into Production Job Search; show product, mold, recipe, quantities and related alarms.
7. Open `/docs` and explain the telemetry endpoint and validated payload.

## 9. Troubleshooting

- API cannot connect to PostgreSQL: wait for the `db` health check; then run `docker compose logs -f api db`.
- Dashboard has no machines: ensure simulator is running and API is reachable at port 8000.
- Machine does not become OFFLINE: ensure the simulator is not still sending data for that machine; wait >15 seconds.
- Port 8000 is occupied: change the host-side port in `docker-compose.yml`, e.g. `8001:8000`, and open port 8001.

## 10. Candidate explanation

The important design decision is separating machine connectivity from production application logic. A machine adapter/simulator normalizes machine-specific data; the API validates the contract; the relational database stores traceable production jobs, telemetry and alarms; the dashboard consumes APIs only. OFFLINE is derived from heartbeat age so a stale RUN value is never presented as current machine state.
