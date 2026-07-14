import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from src.database.models import Base
from src.database.session import get_db
from src.config import settings
from src.main import app

# Create a dedicated engine for testing using the real URL
engine = create_engine(settings.DATABASE_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="session")
def test_db():
    """Create isolated test database schema (tables)."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def db_session(test_db):
    """Provide transactional rollback per test."""
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture(scope="function")
def test_client(db_session):
    """FastAPI TestClient bound to test DB."""
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()

@pytest.fixture
def sample_ups_rule():
    """Pre-built UPS rule for reuse across tests."""
    return {
        "rule_id": "phys-ups-load-001",
        "asset_type": "UPS",
        "parameter": "load_pct",
        "operator": "LT",
        "threshold": 80,
        "unit": "%",
        "severity": "critical",
        "standard": "IEC 62040",
        "section": "5.3"
    }
