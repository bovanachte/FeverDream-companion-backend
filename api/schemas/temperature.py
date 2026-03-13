from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from infrastructer.database.models import Status, RangeStatus


class TemperatureReading(BaseModel):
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

    class Config:
        from_attributes = True