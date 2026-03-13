from pydantic import BaseModel
from datetime import datetime, date
from typing import Optional
from infrastructure.models import Status, RangeStatus


class ChildResponse(BaseModel):
    id: int
    name: str
    code: str
    date_of_birth: date
    model_config = {"from_attributes": True}


class SensorRegister(BaseModel):
    name: str
    hardware_id: str


class SensorResponse(BaseModel):
    id: int
    name: str
    hardware_id: str
    child_id: Optional[int] = None
    model_config = {"from_attributes": True}


class SensorPair(BaseModel):
    child_id: int


class TemperatureCreate(BaseModel):
    child_id: int
    sensor_id: int
    value: float
    measurement_type: str = "forehead"
    recorded_at: str


class TemperatureReadingResponse(BaseModel):
    id: int
    child_id: int
    sensor_id: int
    value: float
    status: Status
    range_status: Optional[RangeStatus] = None
    recorded_at: datetime
    date_created: datetime
    model_config = {"from_attributes": True}