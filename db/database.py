from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import os

# Database URL - for now using SQLite for development
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./viva_ai.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_tables():
    # Import all models to ensure they are registered with SQLAlchemy
    from .models import Base, Task, AgentLog, Approval, WorkflowMemory, Organization, User
    from registry.workflows.workflow_models import WorkflowDefinition, WorkflowVersion
    from registry.templates.template_models import WorkflowTemplate, TemplateVersion
    from observability.cost.cost_models import CostRecord, CostSummary
    
    Base.metadata.create_all(bind=engine)
