from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from db.database import Base
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum

# Cost Component Types
class CostComponentType(str, Enum):
    AGENT = "agent"
    INFRASTRUCTURE = "infrastructure"
    WORKFLOW = "workflow"

# Cost Record Model
class CostRecord(Base):
    """Model for tracking cost records across workflows"""
    __tablename__ = "cost_records"
    
    id = Column(String, primary_key=True, default=lambda: f"cost_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{str(datetime.utcnow().timestamp()).replace('.', '')}")
    workflow_id = Column(String, ForeignKey("tasks.workflow_id"), nullable=False, index=True)
    component_type = Column(String(50), nullable=False)  # agent, infrastructure, workflow
    component_name = Column(String(255), nullable=False)  # PO Agent, Dev Agent, QA Agent, LabOps Agent, cpu, gpu, container
    cost_value = Column(Float, nullable=False)
    cost_unit = Column(String(50), default="units")  # units, credits, etc.
    quantity = Column(Integer, default=1)  # Number of units
    unit_cost = Column(Float, nullable=False)  # Cost per unit
    cost_metadata = Column(String(1000))  # Additional cost metadata (renamed from metadata)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)  # Multi-tenancy
    
    def __repr__(self):
        return f"<CostRecord(id={self.id}, workflow_id={self.workflow_id}, component={self.component_name}, cost={self.cost_value})>"

# Cost Summary Model
class CostSummary(Base):
    """Model for storing aggregated cost summaries"""
    __tablename__ = "cost_summaries"
    
    id = Column(String, primary_key=True, default=lambda: f"summary_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{str(datetime.utcnow().timestamp()).replace('.', '')}")
    workflow_id = Column(String, ForeignKey("tasks.workflow_id"), nullable=False, unique=True, index=True)
    total_cost = Column(Float, nullable=False)
    agent_cost = Column(Float, default=0.0)
    infrastructure_cost = Column(Float, default=0.0)
    component_breakdown = Column(String(2000))  # JSON string of cost breakdown
    cost_insights = Column(String(1000))  # JSON string of cost insights
    recommendations = Column(String(1000))  # JSON string of recommendations
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)  # Multi-tenancy
    
    def __repr__(self):
        return f"<CostSummary(id={self.id}, workflow_id={self.workflow_id}, total_cost={self.total_cost})>"

# Pydantic Models for API
class CostRecordCreate(BaseModel):
    """Pydantic model for creating cost records"""
    workflow_id: str
    component_type: str
    component_name: str
    cost_value: float
    cost_unit: str = "units"
    quantity: int = 1
    unit_cost: float
    cost_metadata: Optional[Dict[str, Any]] = None  # Renamed from metadata
    organization_id: Optional[str] = None

class CostRecordResponse(BaseModel):
    """Response model for cost record data"""
    id: str
    workflow_id: str
    component_type: str
    component_name: str
    cost_value: float
    cost_unit: str
    quantity: int
    unit_cost: float
    metadata: Optional[str]
    timestamp: datetime
    
    class Config:
        from_attributes = True

class CostBreakdown(BaseModel):
    """Cost breakdown by component type"""
    agent_cost: float
    infrastructure_cost: float
    components: Dict[str, float]  # Individual component costs

class CostInsight(BaseModel):
    """Cost insight for Chief of Staff"""
    type: str  # "high_cost", "optimization", "anomaly"
    message: str
    component: Optional[str]
    recommendation: str
    impact: str  # "high", "medium", "low"

class CostSummaryResponse(BaseModel):
    """Response model for cost summary data"""
    workflow_id: str
    total_cost: float
    agent_cost: float
    infrastructure_cost: float
    cost_breakdown: CostBreakdown
    insights: List[CostInsight]
    recommendations: List[str]
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

class WorkflowCostRequest(BaseModel):
    """Request model for workflow cost query"""
    workflow_id: str
    include_breakdown: bool = True
    include_insights: bool = True

class CostAnalyticsResponse(BaseModel):
    """Response model for cost analytics"""
    total_workflows: int
    total_cost: float
    average_cost_per_workflow: float
    cost_trend: List[Dict[str, Any]]  # Cost over time
    top_cost_components: List[Dict[str, Any]]
    cost_efficiency_score: float  # 0-100
