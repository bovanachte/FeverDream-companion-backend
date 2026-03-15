from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from infrastructure.models import TemperatureReading, Sensor, Child, Status, RangeStatus
from infrastructure.database import get_db
from api.schemas import TemperatureCreate, TemperatureReadingResponse
from services.fcm_service import maybe_send_fever_alert

router = APIRouter(prefix="/temperature", tags=["temperature"])


def _calc_status(value: float) -> str:
    return "fever" if value >= 37.5 else "normal"

def _calc_range(current: float, previous: float | None) -> str:
    if previous is None:
        return "stable"
    diff = current - previous
    if abs(diff) < 0.1:
        return "stable"
    if 0.1 <= diff < 0.3:
        return "rising_slowly"
    if diff >= 0.3:
        return "rising_rapidly"
    if -0.3 < diff <= -0.1:
        return "dropping_slowly"
    return "dropping_rapidly"


@router.post("/", status_code=201, response_model=TemperatureReadingResponse)
async def create_reading(reading: TemperatureCreate, db: Session = Depends(get_db)):
    if not db.query(Sensor).filter(Sensor.id == reading.sensor_id).first():
        raise HTTPException(status_code=404, detail="Sensor not found")
    if not db.query(Child).filter(Child.id == reading.child_id).first():
        raise HTTPException(status_code=404, detail="Child not found")
    try:
        recorded_at = (
            datetime.fromisoformat(reading.recorded_at.replace("Z", "+00:00"))
            .astimezone(timezone.utc)
            .replace(tzinfo=None)  # store as naive UTC — avoids session-tz conversion on TIMESTAMP WITHOUT TIME ZONE
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid recorded_at format – use ISO-8601.")
    prev = (
        db.query(TemperatureReading)
        .filter(TemperatureReading.child_id == reading.child_id)
        .order_by(TemperatureReading.recorded_at.desc())
        .first()
    )
    row = TemperatureReading(
        child_id=reading.child_id,
        sensor_id=reading.sensor_id,
        value=reading.value,
        status=_calc_status(reading.value),
        range_status=_calc_range(reading.value, prev.value if prev else None),
        recorded_at=recorded_at,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    child_obj = db.query(Child).filter(Child.id == reading.child_id).first()
    maybe_send_fever_alert(db, reading.child_id, child_obj.name if child_obj else "", reading.value)

    return row


@router.get("/stats/summary")
async def stats(db: Session = Depends(get_db)):
    total = db.query(TemperatureReading).count()
    fever_cnt = db.query(TemperatureReading).filter(TemperatureReading.status == Status.fever).count()
    last = db.query(TemperatureReading).order_by(TemperatureReading.recorded_at.desc()).first()
    return {
        "total_readings": total,
        "fever_readings": fever_cnt,
        "normal_readings": total - fever_cnt,
        "last_reading": TemperatureReadingResponse.model_validate(last) if last else None,
    }


@router.get("/", response_model=List[TemperatureReadingResponse])
async def list_readings(
        child_id: Optional[int] = None,
        sensor_id: Optional[int] = None,
        limit: int = 100,
        db: Session = Depends(get_db),
):
    q = db.query(TemperatureReading)
    if child_id is not None:
        q = q.filter(TemperatureReading.child_id == child_id)
    if sensor_id is not None:
        q = q.filter(TemperatureReading.sensor_id == sensor_id)
    return q.order_by(TemperatureReading.recorded_at.desc()).limit(limit).all()


@router.get("/{reading_id}", response_model=TemperatureReadingResponse)
async def get_reading(reading_id: int, db: Session = Depends(get_db)):
    row = db.query(TemperatureReading).filter(TemperatureReading.id == reading_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Reading not found")
    return row