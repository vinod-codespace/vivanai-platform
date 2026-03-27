from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Integer, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from db.database import Base
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
from datetime import datetime

# SQLAlchemy Models
class WorkflowTemplate(Base):
    """Template model for storing reusable workflow definitions"""
    __tablename__ = "workflow_templates"
    
    id = Column(String, primary_key=True, default=lambda: f"tpl_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{str(datetime.utcnow().timestamp()).replace('.', '')}")
    name = Column(String(255), nullable=False)
    description = Column(Text)
    workflow_id = Column(String, ForeignKey("workflow_definitions.id"), nullable=False)
    input_schema = Column(JSON, nullable=False)
    output_schema = Column(JSON)
    tags = Column(JSON)  # List of strings
    created_by = Column(String(255), nullable=False, default="system")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    is_active = Column(String(10), default="true")  # "true"/"false" as string for SQLite compatibility
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)  # Multi-tenancy
    
    # Relationships
    workflow = relationship("WorkflowDefinition", back_populates="templates")
    versions = relationship("TemplateVersion", back_populates="template", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<WorkflowTemplate(id={self.id}, name={self.name})>"

class TemplateVersion(Base):
    """Version tracking for templates"""
    __tablename__ = "template_versions"
    
    id = Column(String, primary_key=True, default=lambda: f"tplver_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{str(datetime.utcnow().timestamp()).replace('.', '')}")
    template_id = Column(String, ForeignKey("workflow_templates.id"), nullable=False)
    version = Column(String(50), nullable=False)
    description = Column(Text)
    workflow_definition = Column(JSON, nullable=False)  # Complete DAG definition
    input_schema = Column(JSON, nullable=False)
    output_schema = Column(JSON)
    changelog = Column(Text)
    created_by = Column(String(255), nullable=False, default="system")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    template = relationship("WorkflowTemplate", back_populates="versions")
    
    def __repr__(self):
        return f"<TemplateVersion(id={self.id}, template_id={self.template_id}, version={self.version})>"

# Pydantic Models for API
class TemplateInputSchema(BaseModel):
    """Input schema definition for templates"""
    type: str  # "object", "string", "number", etc.
    properties: Dict[str, Any]
    required: List[str] = []
    description: Optional[str] = None

class TemplateOutputSchema(BaseModel):
    """Output schema definition for templates"""
    type: str
    properties: Dict[str, Any]
    description: Optional[str] = None

class WorkflowTemplateCreate(BaseModel):
    """Request model for creating a new template"""
    name: str
    description: Optional[str] = None
    workflow_id: str
    input_schema: TemplateInputSchema
    output_schema: Optional[TemplateOutputSchema] = None
    tags: List[str] = []
    created_by: Optional[str] = "system"

class WorkflowTemplateUpdate(BaseModel):
    """Request model for updating a template"""
    name: Optional[str] = None
    description: Optional[str] = None
    input_schema: Optional[TemplateInputSchema] = None
    output_schema: Optional[TemplateOutputSchema] = None
    tags: Optional[List[str]] = None
    is_active: Optional[str] = None

class WorkflowTemplateResponse(BaseModel):
    """Response model for template data"""
    id: str
    name: str
    description: Optional[str]
    workflow_id: str
    input_schema: TemplateInputSchema
    output_schema: Optional[TemplateOutputSchema]
    tags: List[str]
    created_by: str
    created_at: datetime
    updated_at: Optional[datetime]
    is_active: str
    versions_count: Optional[int] = 0
    
    class Config:
        from_attributes = True

class TemplateVersionCreate(BaseModel):
    """Request model for creating a new template version"""
    template_id: str
    version: str
    description: Optional[str] = None
    workflow_definition: Dict[str, Any]
    input_schema: TemplateInputSchema
    output_schema: Optional[TemplateOutputSchema] = None
    changelog: Optional[str] = None
    created_by: Optional[str] = "system"

class TemplateVersionResponse(BaseModel):
    """Response model for template version data"""
    id: str
    template_id: str
    version: str
    description: Optional[str]
    workflow_definition: Dict[str, Any]
    input_schema: TemplateInputSchema
    output_schema: Optional[TemplateOutputSchema]
    changelog: Optional[str]
    created_by: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class TemplateExecutionRequest(BaseModel):
    """Request model for executing a template"""
    template_id: str
    version: Optional[str] = None  # If not provided, uses latest
    inputs: Dict[str, Any]
    parameters: Optional[Dict[str, Any]] = {}  # Additional execution parameters

class TemplateExecutionResponse(BaseModel):
    """Response model for template execution"""
    template_id: str
    version: str
    execution_id: str
    status: str
    outputs: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    execution_time: Optional[float] = None
    created_at: datetime
