# Fever Companion Backend - Project Documentation

## Project Overview

This companion app is designed to simulate the behavior of a physical sensor device that monitors children's temperatures and sends its data to the main "Fever Dream-applictation." 
It provides a RESTful API for managing children profiles, registering sensors, recording temperature readings, and generating fever alerts via Firebase Cloud Messaging (FCM). 
Additionally, it includes an auto-generator for creating realistic temperature data for development and testing purposes.

---

## Project Structure

```
project/
├── infrastructure/          # Database and ORM layer
│   ├── models.py           # SQLAlchemy ORM models
│   ├── database.py         # Database connection management
│
├── api/                    # API routes and contracts
│   ├── routes/
│   │   ├── children.py     # Children endpoints
│   │   ├── sensors.py      # Sensor management endpoints
│   │   └── temperature.py  # Temperature reading endpoints
│   └── schemas.py          # Pydantic request/response models
│
├── services/               # Business logic layer
│   ├── temperature_generator.py  # Auto-generates test readings
│   └── fcm_service.py      # Firebase Cloud Messaging integration
│
└── main.py                 # FastAPI application entry point
```

---

## Folder Descriptions

### `infrastructure/`

**Purpose:** Contains the data layer - database initialization, connection management, and ORM models that map to PostgreSQL tables.

**Responsibility:**
- Define database schema through SQLAlchemy models
- Initialize and manage database connections
- Provide dependency injection for database sessions to API routes

**Key Concepts:**
- Uses SQLAlchemy ORM (Object-Relational Mapping)
- Stores data in PostgreSQL database
- Supports relationships between Children, Sensors, and Temperature Readings

---

### `api/`

**Purpose:** Contains HTTP API route handlers and data validation schemas.

**Responsibility:**
- Define API endpoints and business logic
- Validate incoming requests using Pydantic schemas
- Transform database models into JSON responses
- Handle HTTP exceptions and error cases

**Subfolders:**
- **`routes/`** - Individual route modules organized by resource
- **`schemas.py`** - Pydantic models for request/response validation

---

### `services/`

**Purpose:** Contains business logic and external service integrations that aren't directly part of the HTTP API.

**Responsibility:**
- Auto-generate temperature data for testing
- Send push notifications via Firebase
- Implement domain logic independent of HTTP concerns

---

## File Descriptions

### `infrastructure/models.py`

**Purpose:** Defines the SQLAlchemy ORM models that map to database tables.

**Key Components:**

| Class | Table | Purpose |
|-------|-------|---------|
| `Status` | (Enum) | Temperature status classification: `normal`, `fever` |
| `RangeStatus` | (Enum) | Temperature trend classification: `stable`, `rising_slowly`, `rising_rapidly`, `dropping_slowly`, `dropping_rapidly` |
| `Child` | `children` | Represents a child being monitored (id, name, date_of_birth, medical_history, code) |
| `Sensor` | `sensors` | Represents a physical temperature sensor (id, name, hardware_id, child_id, is_active) |
| `TemperatureReading` | `temperature_readings` | Records individual temperature measurements (id, child_id, sensor_id, value, status, range_status, recorded_at) |

**Key Functions:**
- `get_database_url()` - Reads PostgreSQL connection string from environment
- `create_db_engine()` - Creates SQLAlchemy engine
- `init_db()` - Creates all tables in the database
- `make_session_factory()` - Creates a session factory for database access

**Relationships:**
```
Child (1) ──→ (Many) Sensor
Child (1) ──→ (Many) TemperatureReading
Sensor (1) ──→ (Many) TemperatureReading
```

---

### `infrastructure/database.py`

**Purpose:** Manages database connection lifecycle and provides dependency injection for FastAPI.

**Key Components:**

| Function | Purpose |
|----------|---------|
| `init_db_dependency(engine)` | Initializes global engine and session factory (called at startup) |
| `get_db()` | FastAPI dependency that yields a database session for each request |

**Important Notes:**
- Uses FastAPI's `Depends()` system for dependency injection
- Ensures database sessions are properly closed after each request
- Must call `init_db_dependency()` before making any database queries

---

### `api/schemas.py`

**Purpose:** Defines Pydantic models for request validation and response serialization.

**Key Models:**

| Model | Purpose |
|-------|---------|
| `ChildResponse` | Response schema for child data (GET endpoints) |
| `SensorRegister` | Request schema for registering new sensors |
| `SensorResponse` | Response schema for sensor data |
| `SensorPair` | Request schema for pairing a sensor to a child |
| `TemperatureCreate` | Request schema for creating temperature readings |
| `TemperatureReadingResponse` | Response schema for temperature reading data |

**Key Settings:**
- `model_config = {"from_attributes": True}` - Enables conversion from SQLAlchemy models to Pydantic models

---

### `api/routes/children.py`

**Purpose:** API endpoints for managing children data.

**Endpoints:**

| Method | Route | Purpose |
|--------|-------|---------|
| `GET` | `/api/v1/children/` | List all children from the database |
| `GET` | `/api/v1/children/{child_id}` | Get a specific child by ID |

**Error Handling:**
- Returns `404 Not Found` if child doesn't exist

**Notes:**
- Reads from the existing `children` table provided by another backend app
- No create/update/delete endpoints (data managed by the other backend)

---

### `api/routes/sensors.py`

**Purpose:** API endpoints for managing temperature sensors.

**Endpoints:**

| Method | Route | Purpose |
|--------|-------|---------|
| `POST` | `/api/v1/sensors/register` | Register a new sensor or get existing sensor |
| `GET` | `/api/v1/sensors/` | List all sensors (optionally filtered by `child_id`) |
| `GET` | `/api/v1/sensors/{sensor_id}` | Get a specific sensor |
| `POST` | `/api/v1/sensors/{sensor_id}/pair` | Pair a sensor to a child |
| `POST` | `/api/v1/sensors/{sensor_id}/unpair` | Unpair a sensor from a child |
| `DELETE` | `/api/v1/sensors/{sensor_id}` | Delete a sensor |

**Key Logic:**
- Sensors identified by unique `hardware_id` (prevents duplicate registration)
- Sensors can be unassigned (`child_id = NULL`)
- Requires valid child_id when pairing

---

### `api/routes/temperature.py`

**Purpose:** API endpoints for recording and retrieving temperature readings.

**Endpoints:**

| Method | Route | Purpose |
|--------|-------|---------|
| `POST` | `/api/v1/temperature/` | Create a new temperature reading |
| `GET` | `/api/v1/temperature/` | List temperature readings (filtered by child or sensor) |
| `GET` | `/api/v1/temperature/{reading_id}` | Get a specific reading |
| `GET` | `/api/v1/temperature/stats/summary` | Get aggregated statistics |

**Key Logic:**

**Status Calculation:**
- `fever` - if temperature ≥ 37.5°C
- `normal` - if temperature < 37.5°C

**Range Status Calculation (compares to previous reading):**
- `stable` - difference < 0.1°C
- `rising_slowly` - 0.1°C ≤ diff < 0.3°C
- `rising_rapidly` - diff ≥ 0.3°C
- `dropping_slowly` - -0.3°C < diff ≤ -0.1°C
- `dropping_rapidly` - diff ≤ -0.3°C

**Features:**
- Parses ISO-8601 timestamps from request
- Stores times as UTC (timezone-naive)
- Automatically triggers fever alerts via `maybe_send_fever_alert()`
- Provides statistics on fever vs. normal readings

---

### `services/fcm_service.py`

**Purpose:** Firebase Cloud Messaging integration for sending fever alerts to parents.

**Key Components:**

| Function | Purpose |
|----------|---------|
| `_init_firebase()` | Initializes Firebase Admin SDK from credentials JSON |
| `_status(value)` | Classifies temperature into alert categories |
| `maybe_send_fever_alert()` | Sends multicast FCM notifications to parent devices |

**Alert Thresholds:**
- `hypothermia` - temperature < 36.0°C
- `fever` - 37.5°C ≤ temperature < 39.0°C
- `high fever` - temperature ≥ 39.0°C
- `normal` - 36.0°C ≤ temperature < 37.5°C

**Alert Flow:**
1. Temperature reading is created
2. `maybe_send_fever_alert()` is called
3. Queries `parents_profiles` and `child_parent_links` tables
4. Sends push notification to all parent FCM tokens
5. Logs any send failures

**Configuration:**
- Requires `FIREBASE_CREDENTIALS_JSON` environment variable
- Queries external parent tables (managed by the main backend app)
- Gracefully disables if Firebase is not configured

---

### `services/temperature_generator.py`

**Purpose:** Auto-generates realistic temperature readings for development/testing without physical sensors.

**Key Components:**

| Class/Method | Purpose |
|--------------|---------|
| `TemperatureGenerator` | Main class for generating test data |
| `generate_readings()` | Creates one reading per child and stores to DB |
| `start(interval_seconds)` | Runs generator in a loop at specified interval |
| `stop()` | Halts the generator |

**Features:**

**Realistic Temperature Simulation:**
- Per-child state tracking (prevents temperature jumps)
- Random fever vs. normal baseline
- Trend simulation (rising, falling, stable)
- Temperature smoothing (70% previous + 30% new + noise)
- Bounds: 35.5°C - 40.5°C

**Status Logic:**
- Uses same classification as main API (`_get_status()`, `_get_range_status()`)
- 30% chance of fever state initially
- 10% chance to flip fever state each cycle

**System Sensor:**
- Creates a virtual sensor with `hardware_id = "SYSTEM-AUTO"`
- All generated readings attributed to this sensor

**Logging:**
- Logs each generated reading with temperature and status
- Logs errors and commits

---

### `main.py`

**Purpose:** FastAPI application entry point, configuration, and lifecycle management.

**Key Components:**

| Component | Purpose |
|-----------|---------|
| `lifespan()` | Async context manager for startup/shutdown logic |
| `app` | FastAPI application instance |
| CORS middleware | Enables cross-origin requests (configured for all origins in dev) |

**Startup Process:**
1. Load environment variables from `.env` file
2. Create database engine
3. Initialize database schema
4. Create session factory
5. Initialize temperature generator (not running yet)
6. Log "API ready" status

**API Routes:**
```
/                           → Health check (root endpoint)
/health                     → Health check
/api/v1/children/...        → Child endpoints
/api/v1/sensors/...         → Sensor endpoints
/api/v1/temperature/...     → Temperature endpoints
/api/v1/generator/start     → Start auto-generator
/api/v1/generator/stop      → Stop auto-generator
/api/v1/generator/status    → Check generator status
```

**Generator Control:**
- Generator starts disabled
- `POST /api/v1/generator/start` to enable (runs every 60 seconds)
- `POST /api/v1/generator/stop` to disable
- `GET /api/v1/generator/status` to check if running

**Server Configuration:**
- Host: `0.0.0.0` (all interfaces)
- Port: `8002`
- Reload: `True` (auto-restart on code changes during development)

---

## Data Flow

### Temperature Reading Flow

```
POST /api/v1/temperature/
    ↓
[TemperatureCreate Schema Validation]
    ↓
[Sensor & Child Validation]
    ↓
[Calculate Status (fever/normal)]
    ↓
[Calculate Range Status (trend)]
    ↓
[Store in temperature_readings Table]
    ↓
[Trigger maybe_send_fever_alert()]
    ↓
[Send FCM Notification to Parents]
    ↓
TemperatureReadingResponse
```

### Auto-Generator Flow

```
POST /api/v1/generator/start
    ↓
TemperatureGenerator.start(60 seconds)
    ↓
[Every 60 seconds]
    ↓
Query all children
    ↓
For each child:
  - Get previous reading
  - Generate realistic next temp
  - Create TemperatureReading
    ↓
Commit all readings
    ↓
Log results
```

---

## Environment Variables

| Variable | Purpose | Example |
|----------|---------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://user:pass@localhost:5432/db` |
| `FIREBASE_CREDENTIALS_JSON` | Firebase service account credentials | JSON object as string |

---

## Dependencies

**Key Libraries:**
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `sqlalchemy` - ORM framework
- `pydantic` - Data validation
- `firebase-admin` - Firebase integration
- `python-dotenv` - Environment variable loading

---

## Notes for Integration

1. **Existing Database**: This backend reads the `children` table from the main backend database
2. **Parent Notifications**: FCM alerts query `parents_profiles` and `child_parent_links` tables from the main backend
3. **One Reading Per Minute**: The auto-generator creates one reading per child every 60 seconds when running
4. **Status Classification**: Temperature thresholds (fever ≥ 37.5°C) and trend detection are configurable in `temperature.py` and `temperature_generator.py`
5. **Sensor Hardware ID**: Unique identifier for physical sensors - prevents duplicates even if registered multiple times

