from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class SensorRegister(BaseModel):
    name: str
    hardware_id: str


class SensorResponse(BaseModel):
    id: int
    name: str
    hardware_id: str
    child_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


class SensorPair(BaseModel):
    child_id: int