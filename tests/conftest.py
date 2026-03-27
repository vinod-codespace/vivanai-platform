import pytest
import asyncio
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from db.database import Base, get_db
from db.models import Task, AgentLog, Approval, WorkflowMemory

# Test database URL (in-memory SQLite)
TEST_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database session for each test."""
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    # Create session
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    
    try:
        yield session
    finally:
        session.close()
        # Drop all tables
        Base.metadata.drop_all(bind=engine)

@pytest.fixture
def sample_workflow_data():
    """Sample workflow data for testing."""
    return {
        "requirement": "Build a simple calculator function"
    }

@pytest.fixture
def sample_task_data():
    """Sample task data for testing."""
    return {
        "workflow_id": "test-workflow-123",
        "name": "Test Task",
        "assigned_agent": "Test Agent",
        "dependencies": [],
        "step_order": 1
    }

@pytest.fixture
def sample_memory_data():
    """Sample memory data for testing."""
    return {
        "workflow_id": "test-workflow-123",
        "agent_name": "Test Agent",
        "step_name": "test_step",
        "memory_key": "test_key",
        "memory_value": {"test": "data"}
    }
