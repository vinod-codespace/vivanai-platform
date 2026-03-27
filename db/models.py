from sqlalchemy import Column, Integer, String, Enum, JSON, DateTime, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from datetime import datetime
from .database import Base

# Import registry models will be done in database.py to avoid circular imports

# Organization Model
class Organization(Base):
    """Organization model for multi-tenancy"""
    __tablename__ = "organizations"
    
    id = Column(String, primary_key=True, default=lambda: f"org_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{str(datetime.utcnow().timestamp()).replace('.', '')}")
    name = Column(String(255), nullable=False, unique=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    is_active = Column(String(10), default="true")  # "true"/"false" as string for SQLite compatibility
    
    # Relationships
    users = relationship("User", back_populates="organization")
    
    def __repr__(self):
        return f"<Organization(id={self.id}, name={self.name})>"

# User Model (Extended)
class User(Base):
    """User model with organization and role information"""
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=lambda: f"user_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{str(datetime.utcnow().timestamp()).replace('.', '')}")
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, unique=True)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=False)
    role = Column(String(50), nullable=False, default="Viewer")  # Admin, Lead, Viewer
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    is_active = Column(String(10), default="true")  # "true"/"false" as string for SQLite compatibility
    
    # Relationships
    organization = relationship("Organization", back_populates="users")
    
    def __repr__(self):
        return f"<User(id={self.id}, name={self.name}, email={self.email}, role={self.role})>"

class TaskStatus(enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class ApprovalStatus(enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"

class Task(Base):
    __tablename__ = "tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    workflow_id = Column(String, index=True)
    name = Column(String, nullable=False)
    status = Column(Enum(TaskStatus), default=TaskStatus.PENDING)
    assigned_agent = Column(String, nullable=False)
    dependencies = Column(JSON, default=list)  # DAG links as list of task IDs
    output = Column(JSON, default=dict)
    step_order = Column(Integer, default=0)  # Order in workflow
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)  # Multi-tenancy
    
    # Relationships
    approvals = relationship("Approval", back_populates="task")
    logs = relationship("AgentLog", back_populates="task")

    def __repr__(self):
        return f"<Task(id={self.id}, workflow_id={self.workflow_id}, name={self.name}, status={self.status})>"

class AgentLog(Base):
    __tablename__ = "agent_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    workflow_id = Column(String, nullable=False, index=True)
    agent_name = Column(String, nullable=False)
    action = Column(String, nullable=False)
    status = Column(String, nullable=False)  # SUCCESS, FAILURE
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    duration = Column(Integer)  # in milliseconds
    input_data = Column(JSON)
    output_data = Column(JSON)
    error_message = Column(Text)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)  # Multi-tenancy
    task_id = Column(Integer, ForeignKey("tasks.id"))
    step_name = Column(String)  # Step name for tracing
    
    # Relationships
    task = relationship("Task", back_populates="logs")

class Approval(Base):
    __tablename__ = "approvals"
    
    id = Column(Integer, primary_key=True, index=True)
    workflow_id = Column(String, nullable=False, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False)
    action = Column(String, nullable=False)  # action requiring approval
    requested_by = Column(String, nullable=False)  # user who requested approval
    status = Column(Enum(ApprovalStatus), default=ApprovalStatus.PENDING)
    approved_by = Column(String)  # user who approved
    approved_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)  # Multi-tenancy
    
    def __repr__(self):
        return f"<Approval(id={self.id}, workflow_id={self.workflow_id}, action={self.action}, status={self.status})>"

    comments = Column(Text)
    
    # Relationships
    task = relationship("Task", back_populates="approvals")

class WorkflowMemory(Base):
    __tablename__ = "workflow_memory"
    
    id = Column(Integer, primary_key=True, index=True)
    workflow_id = Column(String, nullable=False, index=True)
    memory_key = Column(String, nullable=False, index=True)
    memory_value = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)  # Multi-tenancy
    
    def __repr__(self):
        return f"<WorkflowMemory(id={self.id}, workflow_id={self.workflow_id}, key={self.memory_key})>"
