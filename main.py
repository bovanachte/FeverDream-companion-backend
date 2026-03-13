from dotenv import load_dotenv
load_dotenv()

import asyncio
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from infrastructure.models import create_db_engine, init_db, make_session_factory
from infrastructure.database import init_db_dependency
from services.temperature_generator import TemperatureGenerator
from api.routes import children, sensors, temperature



logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_temp_generator: TemperatureGenerator | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _temp_generator

    logger.info("Starting Fever Companion API…")

    engine = create_db_engine()
    init_db(engine)

    session_factory = make_session_factory(engine)
    init_db_dependency(engine)

    _temp_generator = TemperatureGenerator(session_factory)

    logger.info("API ready. Generator is OFF. POST /api/v1/generator/start to enable.")
    yield

    logger.info("Shutting down…")
    if _temp_generator:
        _temp_generator.stop()

app = FastAPI(
    title="Fever Companion API",
    description="Backend for the Fever Companion Flutter app",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # Tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(children.router,    prefix="/api/v1")
app.include_router(sensors.router,     prefix="/api/v1")
app.include_router(temperature.router, prefix="/api/v1")


@app.get("/")
async def root():
    return {"message": "Fever Companion API", "version": "1.0.0", "status": "running"}


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/api/v1/generator/start")
async def start_generator():
    global _temp_generator
    if _temp_generator is None:
        return {"error": "Generator not initialized"}
    if _temp_generator.running:
        return {"status": "already_running"}
    asyncio.create_task(_temp_generator.start(interval_seconds=60))
    return {"status": "started"}


@app.post("/api/v1/generator/stop")
async def stop_generator():
    global _temp_generator
    if _temp_generator is None:
        return {"error": "Generator not initialized"}
    _temp_generator.stop()
    return {"status": "stopped"}


@app.get("/api/v1/generator/status")
async def generator_status():
    global _temp_generator
    return {"running": _temp_generator.running if _temp_generator else False}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8002, reload=True)