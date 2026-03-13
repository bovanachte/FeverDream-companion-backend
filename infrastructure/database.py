from infrastructure.models import make_session_factory

_engine = None
_SessionLocal = None


def init_db_dependency(engine):
    global _engine, _SessionLocal
    _engine = engine
    _SessionLocal = make_session_factory(engine)


def get_db():
    if _SessionLocal is None:
        raise RuntimeError("Database not initialised – call init_db_dependency() first.")
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()