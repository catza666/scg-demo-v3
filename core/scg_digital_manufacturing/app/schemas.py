from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict

MachineStatus = Literal["RUN", "STOP", "ALARM"]

class TelemetryIn(BaseModel):
    machine_id: str = Field(min_length=1, max_length=40)
    timestamp: datetime
    machine_status: MachineStatus
    cycle_time: float = Field(ge=0, le=3600)
    shot_count: int = Field(ge=0)
    injection_pressure: float = Field(ge=0, le=5000)
    barrel_temperature: float = Field(ge=0, le=500)
    job_number: str = Field(min_length=1, max_length=60)
    product_code: str = Field(min_length=1, max_length=60)
    mold_id: str = Field(min_length=1, max_length=60)
    recipe_id: str = Field(min_length=1, max_length=60)
    good_quantity: int = Field(ge=0)
    reject_quantity: int = Field(ge=0)
    alarm_code: str | None = None
    alarm_message: str | None = None

class MachineOut(BaseModel):
    machine_id: str
    name: str
    status: str
    job_number: str | None
    product_code: str | None
    cycle_time: float | None
    shot_count: int | None
    good_quantity: int
    reject_quantity: int
    injection_pressure: float | None
    barrel_temperature: float | None
    last_seen: datetime | None
    seconds_since_seen: float | None

class TelemetryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    machine_id: str
    timestamp: datetime
    machine_status: str
    cycle_time: float
    shot_count: int
    injection_pressure: float
    barrel_temperature: float
    job_number: str
    product_code: str
    good_quantity: int
    reject_quantity: int

class AlarmOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    machine_id: str
    job_number: str | None
    alarm_code: str
    alarm_message: str
    alarm_timestamp: datetime
    is_active: bool
