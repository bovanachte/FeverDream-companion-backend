from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from infrastructure.models import Sensor, Child
from infrastructure.database import get_db
from api.schemas import SensorRegister, SensorResponse, SensorPair

router = APIRouter(prefix="/sensors", tags=["sensors"])


@router.post("/register", status_code=201, response_model=SensorResponse)
async def register_sensor(data: SensorRegister, db: Session = Depends(get_db)):
    existing = db.query(Sensor).filter(Sensor.hardware_id == data.hardware_id).first()
    if existing:
        return existing
    sensor = Sensor(name=data.name, hardware_id=data.hardware_id)
    db.add(sensor)
    db.commit()
    db.refresh(sensor)
    return sensor


@router.get("/", response_model=List[SensorResponse])
async def list_sensors(child_id: Optional[int] = Query(None), db: Session = Depends(get_db)):
    q = db.query(Sensor)
    if child_id is not None:
        q = q.filter(Sensor.child_id == child_id)
    return q.all()


@router.get("/{sensor_id}", response_model=SensorResponse)
async def get_sensor(sensor_id: int, db: Session = Depends(get_db)):
    sensor = db.query(Sensor).filter(Sensor.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")
    return sensor


@router.post("/{sensor_id}/pair", response_model=SensorResponse)
async def pair_sensor(sensor_id: int, data: SensorPair, db: Session = Depends(get_db)):
    sensor = db.query(Sensor).filter(Sensor.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")
    child = db.query(Child).filter(Child.id == data.child_id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")
    sensor.child_id = data.child_id
    db.commit()
    db.refresh(sensor)
    return sensor


@router.post("/{sensor_id}/unpair", response_model=SensorResponse)
async def unpair_sensor(sensor_id: int, db: Session = Depends(get_db)):
    sensor = db.query(Sensor).filter(Sensor.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")
    sensor.child_id = None
    db.commit()
    db.refresh(sensor)
    return sensor


@router.delete("/{sensor_id}")
async def delete_sensor(sensor_id: int, db: Session = Depends(get_db)):
    sensor = db.query(Sensor).filter(Sensor.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")
    db.delete(sensor)
    db.commit()
    return {"message": "Sensor deleted", "sensor_id": sensor_id}