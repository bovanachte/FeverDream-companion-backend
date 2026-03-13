from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from infrastructer.database.models import (
    TemperatureReading as TempReadingModel,
    Sensor as SensorModel,
    Child as ChildModel,
    Status, RangeStatus,
    SessionLocal
)
from api.schemas.temperature import TemperatureReading, TemperatureReadingResponse
from services.temperature_generator import TemperatureGenerator

router = APIRouter()


def get_db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/temperature/", status_code=201, response_model=TemperatureReadingResponse)
async def create_temperature_reading(reading: TemperatureReading, db: Session = Depends(get_db_session)):
    """Record a temperature reading (from sensor simulator)"""
    sensor = db.query(SensorModel).filter(SensorModel.id == reading.sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail="Sensor not found")

    child = db.query(ChildModel).filter(ChildModel.id == reading.child_id).first()
    if not child:
        raise HTTPException(status_code=404, detail="Child not found")

    try:
        recorded_at = datetime.fromisoformat(reading.recorded_at.replace('Z', '+00:00'))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid datetime format")

    # Determine status
    status = Status.fever if reading.value >= 37.5 else Status.normal

    # Get previous reading for range status
    previous_reading = db.query(TempReadingModel).filter(
        TempReadingModel.child_id == reading.child_id
    ).order_by(TempReadingModel.recorded_at.desc()).first()

    range_status = RangeStatus.stable
    if previous_reading:
        diff = reading.value - previous_reading.value
        if abs(diff) < 0.1:
            range_status = RangeStatus.stable
        elif 0.1 <= diff < 0.3:
            range_status = RangeStatus.rising_slowly
        elif diff >= 0.3:
            range_status = RangeStatus.rising_rapidly
        elif -0.3 < diff <= -0.1:
            range_status = RangeStatus.dropping_slowly
        else:
            range_status = RangeStatus.dropping_rapidly

    new_reading = TempReadingModel(
        child_id=reading.child_id,
        sensor_id=reading.sensor_id,
        value=reading.value,
        status=status,
        range_status=range_status,
        recorded_at=recorded_at
    )

    db.add(new_reading)
    db.commit()
    db.refresh(new_reading)

    return new_reading


@router.get("/temperature/", response_model=List[TemperatureReadingResponse])
async def get_temperature_readings(
        child_id: Optional[int] = None,
        sensor_id: Optional[int] = None,
        limit: int = 100,
        db: Session = Depends(get_db_session)
):
    """Get temperature readings with optional filters"""
    query = db.query(TempReadingModel)

    if child_id is not None:
        query = query.filter(TempReadingModel.child_id == child_id)

    if sensor_id is not None:
        query = query.filter(TempReadingModel.sensor_id == sensor_id)

    readings = query.order_by(TempReadingModel.recorded_at.desc()).limit(limit).all()
    return readings


@router.get("/temperature/{reading_id}", response_model=TemperatureReadingResponse)
async def get_temperature_reading(reading_id: int, db: Session = Depends(get_db_session)):
    """Get a specific temperature reading"""
    reading = db.query(TempReadingModel).filter(TempReadingModel.id == reading_id).first()
    if not reading:
        raise HTTPException(status_code=404, detail="Reading not found")
    return reading


@router.delete("/temperature/{reading_id}")
async def delete_temperature_reading(reading_id: int, db: Session = Depends(get_db_session)):
    """Delete a temperature reading"""
    reading = db.query(TempReadingModel).filter(TempReadingModel.id == reading_id).first()
    if not reading:
        raise HTTPException(status_code=404, detail="Reading not found")

    db.delete(reading)
    db.commit()

    return {"message": "Reading deleted successfully"}


@router.get("/stats")
async def get_stats(db: Session = Depends(get_db_session)):
    """Get system statistics"""
    total_children = db.query(ChildModel).count()
    total_sensors = db.query(SensorModel).count()
    paired_sensors = db.query(SensorModel).filter(SensorModel.child_id.isnot(None)).count()
    total_readings = db.query(TempReadingModel).count()

    fever_readings = db.query(TempReadingModel).filter(
        TempReadingModel.status == Status.fever
    ).count()

    last_reading = db.query(TempReadingModel).order_by(
        TempReadingModel.date_created.desc()
    ).first()

    return {
        "total_children": total_children,
        "total_sensors": total_sensors,
        "paired_sensors": paired_sensors,
        "total_readings": total_readings,
        "fever_readings": fever_readings,
        "normal_readings": total_readings - fever_readings,
        "last_reading": TemperatureReadingResponse.from_orm(last_reading) if last_reading else None
    }


@router.get("/generator/status")
async def get_generator_status():
    """Get the status of the automatic temperature generator"""
    # This would need to be accessed from the main app's temp_generator instance
    return {"running": True, "interval_seconds": 60}


@router.post("/generator/trigger")
async def trigger_generation(db: Session = Depends(get_db_session)):
    """Manually trigger temperature generation"""
    temp_gen = TemperatureGenerator(lambda: db)
    await temp_gen.generate_readings()
    return {"message": "Temperature generation triggered"}