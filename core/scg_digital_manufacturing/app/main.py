import os, logging
from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy import desc, select, func
from .database import Base, engine, get_db
from .models import Machine, ProductionJob, MachineTelemetry, Alarm
from .schemas import TelemetryIn, TelemetryOut, AlarmOut

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("production-monitor")
OFFLINE_THRESHOLD = int(os.getenv("OFFLINE_THRESHOLD_SECONDS", "15"))
app = FastAPI(title="SCG Digital Manufacturing - Production Monitoring", version="1.0.0")
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables ready")

@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse("static/index.html")

@app.get("/health")
def health():
    return {"status": "ok", "service": "production-monitoring-api", "timestamp": datetime.now(timezone.utc)}

@app.post("/api/v1/telemetry", status_code=201)
def ingest_telemetry(payload: TelemetryIn, db: Session = Depends(get_db)):
    machine = db.get(Machine, payload.machine_id)
    if machine is None:
        machine = Machine(id=payload.machine_id, name=payload.machine_id)
        db.add(machine)
        db.flush()
    telemetry = MachineTelemetry(
        machine_id=payload.machine_id, timestamp=payload.timestamp,
        machine_status=payload.machine_status, cycle_time=payload.cycle_time,
        shot_count=payload.shot_count, injection_pressure=payload.injection_pressure,
        barrel_temperature=payload.barrel_temperature, job_number=payload.job_number,
        product_code=payload.product_code, good_quantity=payload.good_quantity,
        reject_quantity=payload.reject_quantity)
    db.add(telemetry)
    job = db.scalar(select(ProductionJob).where(
        ProductionJob.machine_id == payload.machine_id,
        ProductionJob.job_number == payload.job_number,
        ProductionJob.ended_at.is_(None)))
    if job is None:
        job = ProductionJob(job_number=payload.job_number, machine_id=payload.machine_id,
            product_code=payload.product_code, mold_id=payload.mold_id,
            recipe_id=payload.recipe_id, planned_quantity=max(payload.good_quantity + payload.reject_quantity, 1000))
        db.add(job)
    job.good_quantity = payload.good_quantity
    job.reject_quantity = payload.reject_quantity
    if payload.machine_status == "ALARM" and payload.alarm_code:
        existing = db.scalar(select(Alarm).where(Alarm.machine_id == payload.machine_id,
            Alarm.alarm_code == payload.alarm_code, Alarm.is_active.is_(True)))
        if existing is None:
            db.add(Alarm(machine_id=payload.machine_id, job_number=payload.job_number,
                alarm_code=payload.alarm_code, alarm_message=payload.alarm_message or "Machine alarm"))
    elif payload.machine_status != "ALARM":
        active = db.scalars(select(Alarm).where(Alarm.machine_id == payload.machine_id, Alarm.is_active.is_(True))).all()
        for alarm in active:
            alarm.is_active = False
            alarm.cleared_at = datetime.now(timezone.utc)
    db.commit()
    logger.info("Telemetry received machine=%s status=%s job=%s", payload.machine_id, payload.machine_status, payload.job_number)
    return {"accepted": True, "machine_id": payload.machine_id, "telemetry_id": telemetry.id}

def latest_for_machine(db: Session, machine_id: str):
    return db.scalar(select(MachineTelemetry).where(MachineTelemetry.machine_id == machine_id).order_by(desc(MachineTelemetry.timestamp)).limit(1))

@app.get("/api/v1/machines")
def list_machines(db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    result = []
    for machine in db.scalars(select(Machine).where(Machine.is_enabled.is_(True)).order_by(Machine.id)).all():
        latest = latest_for_machine(db, machine.id)
        last_seen = latest.timestamp if latest else None
        if last_seen is not None and last_seen.tzinfo is None:
            last_seen = last_seen.replace(tzinfo=timezone.utc)
        age = (now - last_seen).total_seconds() if last_seen else None
        offline = age is None or age > OFFLINE_THRESHOLD
        status = "OFFLINE" if offline else latest.machine_status
        result.append({"machine_id": machine.id, "name": machine.name, "status": status,
            "job_number": latest.job_number if latest else None, "product_code": latest.product_code if latest else None,
            "cycle_time": latest.cycle_time if latest else None, "shot_count": latest.shot_count if latest else None,
            "good_quantity": latest.good_quantity if latest else 0, "reject_quantity": latest.reject_quantity if latest else 0,
            "injection_pressure": latest.injection_pressure if latest else None,
            "barrel_temperature": latest.barrel_temperature if latest else None,
            "last_seen": last_seen, "seconds_since_seen": round(age, 1) if age is not None else None})
    return result

@app.get("/api/v1/summary")
def summary(db: Session = Depends(get_db)):
    machines = list_machines(db)
    counts = {s: sum(1 for m in machines if m["status"] == s) for s in ["RUN", "STOP", "ALARM", "OFFLINE"]}
    good = sum(m["good_quantity"] for m in machines)
    reject = sum(m["reject_quantity"] for m in machines)
    return {"total_machines": len(machines), "counts": counts, "good_quantity": good,
            "reject_quantity": reject, "active_alarms": db.scalar(select(func.count(Alarm.id)).where(Alarm.is_active.is_(True))) or 0}

@app.get("/api/v1/history", response_model=list[TelemetryOut])
def history(machine_id: str, start: datetime | None = None, end: datetime | None = None,
            limit: int = Query(300, ge=1, le=5000), db: Session = Depends(get_db)):
    query = select(MachineTelemetry).where(MachineTelemetry.machine_id == machine_id)
    if start: query = query.where(MachineTelemetry.timestamp >= start)
    if end: query = query.where(MachineTelemetry.timestamp <= end)
    return db.scalars(query.order_by(desc(MachineTelemetry.timestamp)).limit(limit)).all()

@app.get("/api/v1/alarms", response_model=list[AlarmOut])
def alarms(active_only: bool = True, limit: int = Query(100, ge=1, le=1000), db: Session = Depends(get_db)):
    query = select(Alarm)
    if active_only: query = query.where(Alarm.is_active.is_(True))
    return db.scalars(query.order_by(desc(Alarm.alarm_timestamp)).limit(limit)).all()

@app.get("/api/v1/jobs/{job_number}")
def search_job(job_number: str, db: Session = Depends(get_db)):
    jobs = db.scalars(select(ProductionJob).where(ProductionJob.job_number.ilike(f"%{job_number}%")).order_by(desc(ProductionJob.started_at))).all()
    if not jobs: raise HTTPException(status_code=404, detail="Job Number not found")
    response = []
    for job in jobs:
        related_alarms = db.scalars(select(Alarm).where(Alarm.job_number == job.job_number).order_by(desc(Alarm.alarm_timestamp))).all()
        response.append({"job_number": job.job_number, "machine_id": job.machine_id, "product_code": job.product_code,
            "mold_id": job.mold_id, "recipe_id": job.recipe_id, "planned_quantity": job.planned_quantity,
            "good_quantity": job.good_quantity, "reject_quantity": job.reject_quantity,
            "started_at": job.started_at, "ended_at": job.ended_at,
            "alarms": [{"alarm_code": a.alarm_code, "alarm_message": a.alarm_message, "timestamp": a.alarm_timestamp, "active": a.is_active} for a in related_alarms]})
    return response

@app.post("/api/v1/alarms/{alarm_id}/acknowledge")
def acknowledge_alarm(alarm_id: int, db: Session = Depends(get_db)):
    alarm = db.get(Alarm, alarm_id)
    if alarm is None: raise HTTPException(status_code=404, detail="Alarm not found")
    alarm.is_active = False
    alarm.cleared_at = datetime.now(timezone.utc)
    db.commit()
    return {"acknowledged": True, "alarm_id": alarm_id}
