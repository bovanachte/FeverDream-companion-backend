import enum
import os
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Float, DateTime,
    Text, Date, ForeignKey, Enum, Boolean, create_engine
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

Base = declarative_base()



class RangeStatus(str, enum.Enum):
    stable           = "stable"
    rising_slowly    = "rising_slowly"
    dropping_slowly  = "dropping_slowly"
    rising_rapidly   = "rising_rapidly"
    dropping_rapidly = "dropping_rapidly"


class Status(str, enum.Enum):
    normal = "normal"
    fever  = "fever"

class Child(Base):
    __tablename__ = "children"

    id               = Column(Integer, primary_key=True, index=True)
    name             = Column(String, nullable=False)
    date_of_birth    = Column(Date, nullable=False)
    medical_history  = Column(Text)
    code             = Column(String, unique=True, nullable=False)
    date_created     = Column(DateTime, default=datetime.now)
    date_modified    = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    temperature_readings = relationship("TemperatureReading", back_populates="child")
    sensors              = relationship("Sensor", back_populates="child")


class Sensor(Base):
    __tablename__ = "sensors"

    id          = Column(Integer, primary_key=True, index=True)
    name        = Column(String, nullable=False)
    hardware_id = Column(String, unique=True, nullable=False, index=True)
    child_id    = Column(Integer, ForeignKey("children.id"), nullable=True)
    is_active   = Column(Boolean, nullable=False, default=False, server_default="false")

    child                = relationship("Child", back_populates="sensors")
    temperature_readings = relationship("TemperatureReading", back_populates="sensor")


class TemperatureReading(Base):
    __tablename__ = "temperature_readings"

    id           = Column(Integer, primary_key=True, index=True)
    child_id     = Column(Integer, ForeignKey("children.id"), nullable=False, index=True)
    sensor_id    = Column(Integer, ForeignKey("sensors.id"), nullable=False)
    value        = Column(Float, nullable=False)
    range_status = Column(String, nullable=True)
    status       = Column(String, nullable=False)
    recorded_at  = Column(DateTime, nullable=False)
    date_created = Column(DateTime, default=datetime.now)
    date_modified= Column(DateTime, default=datetime.now, onupdate=datetime.now)

    child  = relationship("Child", back_populates="temperature_readings")
    sensor = relationship("Sensor", back_populates="temperature_readings")

def get_database_url() -> str:
    url = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:password@localhost:5432/backend_app"
    )
    return url.replace("postgresql+asyncpg://", "postgresql://")


def create_db_engine():
    return create_engine(get_database_url())


def init_db(engine):
    Base.metadata.create_all(bind=engine)


def make_session_factory(engine):
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)