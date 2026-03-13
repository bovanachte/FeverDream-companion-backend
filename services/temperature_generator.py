import asyncio
import logging
import random
from datetime import datetime

from infrastructure.models import (
    Child, Sensor, TemperatureReading,
    Status, RangeStatus
)

logger = logging.getLogger(__name__)


class TemperatureGenerator:

    SYSTEM_HW_ID = "SYSTEM-AUTO"

    def __init__(self, session_factory):
        self._session_factory = session_factory
        self.running = False
        # Per-child state so temperatures don't jump wildly
        self._child_states: dict[int, dict] = {}


    @staticmethod
    def _get_status(temp: float) -> Status:
        return Status.fever if temp >= 37.5 else Status.normal

    @staticmethod
    def _get_range_status(current: float, previous: float | None) -> RangeStatus:
        if previous is None:
            return RangeStatus.stable
        diff = current - previous
        if abs(diff) < 0.1:
            return RangeStatus.stable
        if 0.1 <= diff < 0.3:
            return RangeStatus.rising_slowly
        if diff >= 0.3:
            return RangeStatus.rising_rapidly
        if -0.3 < diff <= -0.1:
            return RangeStatus.dropping_slowly
        return RangeStatus.dropping_rapidly

    def _next_temp(self, child_id: int, previous: float | None) -> float:
        state = self._child_states.setdefault(child_id, {
            "fevering": random.random() < 0.3,
            "trend": random.choice(["rising", "falling", "stable"]),
        })

        if random.random() < 0.1:
            state["fevering"] = not state["fevering"]
            state["trend"] = random.choice(["rising", "falling", "stable"])

        base = (
            random.uniform(37.5, 39.5) if state["fevering"]
            else random.uniform(36.0, 37.4)
        )

        if previous is not None:
            temp = previous * 0.7 + base * 0.3 + random.uniform(-0.2, 0.2)
            temp = max(35.5, min(40.5, temp))
        else:
            temp = base

        return round(temp, 1)


    def _get_or_create_system_sensor(self, db) -> Sensor:
        sensor = db.query(Sensor).filter(
            Sensor.hardware_id == self.SYSTEM_HW_ID
        ).first()
        if not sensor:
            sensor = Sensor(name="Auto Generator", hardware_id=self.SYSTEM_HW_ID)
            db.add(sensor)
            db.commit()
            db.refresh(sensor)
        return sensor

    async def generate_readings(self):
        db = self._session_factory()
        try:
            children = db.query(Child).all()
            if not children:
                logger.warning("No children in database – skipping generation cycle.")
                return

            system_sensor = self._get_or_create_system_sensor(db)

            for child in children:
                prev = (
                    db.query(TemperatureReading)
                    .filter(TemperatureReading.child_id == child.id)
                    .order_by(TemperatureReading.recorded_at.desc())
                    .first()
                )
                prev_val = prev.value if prev else None
                temp = self._next_temp(child.id, prev_val)

                reading = TemperatureReading(
                    child_id    = child.id,
                    sensor_id   = system_sensor.id,
                    value       = temp,
                    status      = self._get_status(temp),
                    range_status= self._get_range_status(temp, prev_val),
                    recorded_at = datetime.utcnow(),
                )
                db.add(reading)
                logger.info(
                    "Generated reading: child=%s  %.1f °C  %s",
                    child.name, temp, reading.status.value
                )

            db.commit()
            logger.info("Committed %d readings.", len(children))

        except Exception:
            logger.exception("Error generating readings")
            db.rollback()
        finally:
            db.close()


    async def start(self, interval_seconds: int = 60):
        self.running = True
        logger.info("Auto-generator started (interval=%ds).", interval_seconds)
        while self.running:
            await self.generate_readings()
            await asyncio.sleep(interval_seconds)

    def stop(self):
        self.running = False
        logger.info("Auto-generator stopped.")