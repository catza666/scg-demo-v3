from datetime import datetime, timezone
from sqlalchemy import String, Integer, Float, DateTime, Boolean, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

def utcnow():
    return datetime.now(timezone.utc)

class Machine(Base):
    __tablename__ = "machines"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    location: Mapped[str] = mapped_column(String(100), default="Production Line 1")
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    jobs: Mapped[list["ProductionJob"]] = relationship(back_populates="machine")
    telemetry: Mapped[list["MachineTelemetry"]] = relationship(back_populates="machine")

class ProductionJob(Base):
    __tablename__ = "production_jobs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    job_number: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id"), index=True)
    product_code: Mapped[str] = mapped_column(String(60), nullable=False)
    mold_id: Mapped[str] = mapped_column(String(60), nullable=False)
    recipe_id: Mapped[str] = mapped_column(String(60), nullable=False)
    planned_quantity: Mapped[int] = mapped_column(Integer, default=1000)
    good_quantity: Mapped[int] = mapped_column(Integer, default=0)
    reject_quantity: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    machine: Mapped[Machine] = relationship(back_populates="jobs")

class MachineTelemetry(Base):
    __tablename__ = "machine_telemetry"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id"), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    machine_status: Mapped[str] = mapped_column(String(20), nullable=False)
    cycle_time: Mapped[float] = mapped_column(Float, nullable=False)
    shot_count: Mapped[int] = mapped_column(Integer, nullable=False)
    injection_pressure: Mapped[float] = mapped_column(Float, nullable=False)
    barrel_temperature: Mapped[float] = mapped_column(Float, nullable=False)
    job_number: Mapped[str] = mapped_column(String(60), index=True)
    product_code: Mapped[str] = mapped_column(String(60))
    good_quantity: Mapped[int] = mapped_column(Integer, default=0)
    reject_quantity: Mapped[int] = mapped_column(Integer, default=0)
    machine: Mapped[Machine] = relationship(back_populates="telemetry")

Index("ix_telemetry_machine_timestamp", MachineTelemetry.machine_id, MachineTelemetry.timestamp)

class Alarm(Base):
    __tablename__ = "alarms"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id"), index=True)
    job_number: Mapped[str | None] = mapped_column(String(60), index=True)
    alarm_code: Mapped[str] = mapped_column(String(40), nullable=False)
    alarm_message: Mapped[str] = mapped_column(String(255), nullable=False)
    alarm_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    cleared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
