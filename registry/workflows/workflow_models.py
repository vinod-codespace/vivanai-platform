from sqlalchemy import Column, String, Text, DateTime, Integer, JSON, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from db.database import Base
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
from datetime import datetime

# SQLAlchemy Models
class WorkflowDefinition(Base):
    """Model for storing workflow definitions"""
    __tablename__ = "workflow_definitions"
    
    id = Column(String, primary_key=True, default=lambda: f"wf_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{str(datetime.utcnow().timestamp()).replace('.', '')}")
    name = Column(String(255), nullable=False)
    description = Column(Text)
    dag_definition = Column(JSON, nullable=False)  # Complete DAG structure
    agent_sequence = Column(JSON)  # Ordered list of agents
    dependencies = Column(JSON)  # Dependency mapping
    workflow_metadata = Column(JSON)  # Additional workflow metadata (renamed from metadata)
    created_by = Column(String(255), nullable=False, default="system")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    is_active = Column(String(10), default="true")  # "true"/"false" as string for SQLite compatibility
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)  # Multi-tenancy
    
    # Relationships
    templates = relationship("WorkflowTemplate", back_populates="workflow")
    versions = relationship("WorkflowVersion", back_populates="workflow", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<WorkflowDefinition(id={self.id}, name={self.name})>"

class WorkflowVersion(Base):
    """Version tracking for workflow definitions"""
    __tablename__ = "workflow_versions"
    
    id = Column(String, primary_key=True, default=lambda: f"wfver_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{str(datetime.utcnow().timestamp()).replace('.', '')}")
    workflow_id = Column(String, ForeignKey("workflow_definitions.id"), nullable=False)
    version = Column(String(50), nullable=False)
    description = Column(Text)
    dag_definition = Column(JSON, nullable=False)
    agent_sequence = Column(JSON)
    dependencies = Column(JSON)
    version_metadata = Column(JSON)  # Additional version metadata (renamed from metadata)
    changelog = Column(Text)
    created_by = Column(String(255), nullable=False, default="system")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    workflow = relationship("WorkflowDefinition", back_populates="versions")
    
    def __repr__(self):
        return f"<WorkflowVersion(id={self.id}, workflow_id={self.workflow_id}, version={self.version})>"

# Pydantic Models for API
class WorkflowDefinitionCreate(BaseModel):
    """Request model for creating a new workflow definition"""
    name: str
    description: Optional[str] = None
    dag_definition: Dict[str, Any]
    agent_sequence: Optional[List[str]] = []
    dependencies: Optional[Dict[str, List[str]]] = {}
    metadata: Optional[Dict[str, Any]] = {}
    created_by: Optional[str] = "system"

class WorkflowDefinitionUpdate(BaseModel):
    """Request model for updating a workflow definition"""
    name: Optional[str] = None
    description: Optional[str] = None
    dag_definition: Optional[Dict[str, Any]] = None
    agent_sequence: Optional[List[str]] = None
    dependencies: Optional[Dict[str, List[str]]] = None
    metadata: Optional[Dict[str, Any]] = None
    is_active: Optional[str] = None

class WorkflowDefinitionResponse(BaseModel):
    """Response model for workflow definition data"""
    id: str
    name: str
    description: Optional[str]
    dag_definition: Dict[str, Any]
    agent_sequence: List[str]
    dependencies: Dict[str, List[str]]
    metadata: Dict[str, Any]
    created_by: str
    created_at: datetime
    updated_at: Optional[datetime]
    is_active: str
    templates_count: Optional[int] = 0
    versions_count: Optional[int] = 0
    
    class Config:
        from_attributes = True

class WorkflowVersionCreate(BaseModel):
    """Request model for creating a new workflow version"""
    workflow_id: str
    version: str
    description: Optional[str] = None
    dag_definition: Dict[str, Any]
    agent_sequence: Optional[List[str]] = []
    dependencies: Optional[Dict[str, List[str]]] = {}
    metadata: Optional[Dict[str, Any]] = {}
    changelog: Optional[str] = None
    created_by: Optional[str] = "system"

class WorkflowVersionResponse(BaseModel):
    """Response model for workflow version data"""
    id: str
    workflow_id: str
    version: str
    description: Optional[str]
    dag_definition: Dict[str, Any]
    agent_sequence: List[str]
    dependencies: Dict[str, List[str]]
    metadata: Dict[str, Any]
    changelog: Optional[str]
    created_by: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class WorkflowExecutionRequest(BaseModel):
    """Request model for executing a workflow"""
    workflow_id: str
    version: Optional[str] = None  # If not provided, uses latest
    inputs: Dict[str, Any]
    parameters: Optional[Dict[str, Any]] = {}  # Additional execution parameters

class WorkflowExecutionResponse(BaseModel):
    """Response model for workflow execution"""
    workflow_id: str
    version: str
    execution_id: str
    status: str
    outputs: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    execution_time: Optional[float] = None
    created_at: datetime
