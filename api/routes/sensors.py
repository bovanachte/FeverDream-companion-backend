from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List

from infrastructer.database.models import Sensor as SensorModel, Child as ChildModel, SessionLocal
from api.schemas.sensors import SensorRegister, SensorResponse, SensorPair

router = APIRouter()


def get_db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/sensors/register", status_code=201, response_model=SensorResponse)
async def register_sensor(sensor_data: SensorRegister, db: Session = Depends(get_db_session)):
    """Register a new sensor"""
    existing_sensor = db.query(SensorModel).filter(
        SensorModel.hardware_id == sensor_data.hardware_id
    ).first()

    if existing_sensor:
        return existing_sensor

    new_sensor = SensorModel(
        name=sensor_data.name,
        hardware_id=sensor_data.hardware_id
    )

    db.add(new_sensor)
    db.commit()
    db.refresh(new_sensor)

    return new_sensor


@router.get("/sensors", response_model=List[SensorResponse])
async def list_sensors(db: Session = Depends(get_db_session)):
    """List all sensors"""
    sensors = db.query(SensorModel).all()
    return sensors


@router.get("/sensors/{sensor_id}", response_model=SensorResponse)
async def get_sensor(sensor_id: int, db: Session = Depends(get_db_session)):
    """Get a specific sensor by ID"""
    sensor = db.query(SensorModel).filter(SensorModel.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")
    return sensor


@router.post("/sensors/{sensor_id}/pair")
async def pair_sensor(sensor_id: int, pair_data: SensorPair, db: Session = Depends(get_db_session)):
    """Pair a sensor with a child"""
    sensor = db.query(SensorModel).filter(SensorModel.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")

    child = db.query(ChildModel).filter(ChildModel.id == pair_data.child_id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")

    sensor.child_id = pair_data.child_id
    db.commit()

    return {
        "message": "Sensor paired successfully",
        "sensor_id": sensor_id,
        "child_id": pair_data.child_id
    }


@router.post("/sensors/{sensor_id}/unpair")
async def unpair_sensor(sensor_id: int, db: Session = Depends(get_db_session)):
    """Unpair a sensor from a child"""
    sensor = db.query(SensorModel).filter(SensorModel.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")

    sensor.child_id = None
    db.commit()

    return {"message": "Sensor unpaired successfully", "sensor_id": sensor_id}


@router.delete("/sensors/{sensor_id}")
async def delete_sensor(sensor_id: int, db: Session = Depends(get_db_session)):
    """Delete a sensor"""
    sensor = db.query(SensorModel).filter(SensorModel.id == sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")

    db.delete(sensor)
    db.commit()

    return {"message": "Sensor deleted successfully"}