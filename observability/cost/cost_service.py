from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from datetime import datetime
import json

from .cost_models import CostRecord, CostSummary, CostRecordCreate, CostSummaryResponse, CostBreakdown, CostInsight
from .cost_calculator import CostCalculator

class CostService:
    """Service for managing cost tracking and analytics"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def log_cost(self, cost_record: CostRecordCreate) -> str:
        """Log a cost record"""
        try:
            record = CostRecord(
                workflow_id=cost_record.workflow_id,
                component_type=cost_record.component_type,
                component_name=cost_record.component_name,
                cost_value=cost_record.cost_value,
                cost_unit=cost_record.cost_unit,
                quantity=cost_record.quantity,
                unit_cost=cost_record.unit_cost,
                cost_metadata=cost_record.cost_metadata,
                organization_id=cost_record.organization_id or "default_org"  # Add default
            )
            
            self.db.add(record)
            self.db.commit()
            self.db.refresh(record)
            
            return record.id
            
        except Exception as e:
            self.db.rollback()
            raise e
    
    def log_agent_cost(self, workflow_id: str, agent_name: str, execution_time_ms: float = 1000) -> str:
        """Convenience method to log agent execution cost"""
        cost_record = CostCalculator.calculate_agent_cost(agent_name, execution_time_ms)
        cost_record.workflow_id = workflow_id
        return self.log_cost(cost_record)
    
    def log_infrastructure_cost(self, workflow_id: str, resource_type: str, operation: str = "provision", quantity: int = 1) -> str:
        """Convenience method to log infrastructure cost"""
        cost_record = CostCalculator.calculate_infrastructure_cost(resource_type, operation, quantity)
        cost_record.workflow_id = workflow_id
        return self.log_cost(cost_record)
    
    def get_workflow_cost(self, workflow_id: str, include_breakdown: bool = True, include_insights: bool = True) -> Optional[Dict[str, Any]]:
        """Get cost summary for a workflow"""
        try:
            # Check if we have a cached summary
            summary = self.db.query(CostSummary).filter(CostSummary.workflow_id == workflow_id).first()
            
            if summary:
                cost_data = {
                    "workflow_id": summary.workflow_id,
                    "total_cost": summary.total_cost,
                    "agent_cost": summary.agent_cost,
                    "infrastructure_cost": summary.infrastructure_cost,
                    "created_at": summary.created_at,
                    "updated_at": summary.updated_at
                }
                
                if include_breakdown and summary.component_breakdown:
                    cost_data["breakdown"] = json.loads(summary.component_breakdown)
                
                if include_insights and summary.cost_insights:
                    cost_data["insights"] = json.loads(summary.cost_insights)
                    cost_data["recommendations"] = json.loads(summary.recommendations) if summary.recommendations else []
                
                return cost_data
            
            # Calculate cost from records
            cost_records = self.db.query(CostRecord).filter(CostRecord.workflow_id == workflow_id).all()
            
            if not cost_records:
                return None
            
            # Convert to CostRecordCreate objects
            record_creates = []
            for record in cost_records:
                record_creates.append(CostRecordCreate(
                    workflow_id=record.workflow_id,
                    component_type=record.component_type,
                    component_name=record.component_name,
                    cost_value=record.cost_value,
                    cost_unit=record.cost_unit,
                    quantity=record.quantity,
                    unit_cost=record.unit_cost,
                    cost_metadata=record.cost_metadata
                ))
            
            # Calculate cost summary
            cost_data = CostCalculator.calculate_workflow_cost(workflow_id, record_creates)
            
            # Cache the summary
            self._cache_cost_summary(cost_data)
            
            return cost_data
            
        except Exception as e:
            raise e
    
    def get_cost_breakdown(self, workflow_id: str) -> Optional[CostBreakdown]:
        """Get detailed cost breakdown for a workflow"""
        cost_data = self.get_workflow_cost(workflow_id, include_breakdown=True, include_insights=False)
        
        if cost_data and "breakdown" in cost_data:
            breakdown_data = cost_data["breakdown"]
            return CostBreakdown(
                agent_cost=breakdown_data["agent_cost"],
                infrastructure_cost=breakdown_data["infrastructure_cost"],
                components=breakdown_data["components"]
            )
        
        return None
    
    def get_cost_insights(self, workflow_id: str) -> List[CostInsight]:
        """Get cost insights for a workflow"""
        cost_data = self.get_workflow_cost(workflow_id, include_breakdown=False, include_insights=True)
        
        if cost_data and "insights" in cost_data:
            insights_data = cost_data["insights"]
            return [CostInsight(**insight) for insight in insights_data]
        
        return []
    
    def get_cost_analytics(self, limit: int = 100) -> Dict[str, Any]:
        """Get overall cost analytics"""
        try:
            # Total workflows and cost
            total_workflows = self.db.query(func.count(func.distinct(CostRecord.workflow_id))).scalar() or 0
            total_cost = self.db.query(func.sum(CostRecord.cost_value)).scalar() or 0.0
            
            if total_workflows == 0:
                return {
                    "total_workflows": 0,
                    "total_cost": 0.0,
                    "average_cost_per_workflow": 0.0,
                    "cost_trend": [],
                    "top_cost_components": [],
                    "cost_efficiency_score": 100.0
                }
            
            average_cost = total_cost / total_workflows
            
            # Cost trend over time (last 10 workflows)
            recent_costs = self.db.query(
                CostRecord.workflow_id,
                func.sum(CostRecord.cost_value).label('total_cost'),
                func.date(CostRecord.timestamp).label('date')
            ).group_by(CostRecord.workflow_id, func.date(CostRecord.timestamp))\
             .order_by(func.date(CostRecord.timestamp).desc())\
             .limit(10).all()
            
            cost_trend = [
                {"date": str(item.date), "cost": float(item.total_cost)}
                for item in recent_costs
            ]
            
            # Top cost components
            component_costs = self.db.query(
                CostRecord.component_name,
                func.sum(CostRecord.cost_value).label('total_cost'),
                func.count(CostRecord.id).label('usage_count')
            ).group_by(CostRecord.component_name)\
             .order_by(func.sum(CostRecord.cost_value).desc())\
             .limit(5).all()
            
            top_cost_components = [
                {
                    "component": item.component_name,
                    "total_cost": float(item.total_cost),
                    "usage_count": item.usage_count,
                    "avg_cost": float(item.total_cost / item.usage_count)
                }
                for item in component_costs
            ]
            
            # Cost efficiency score (mock calculation)
            efficiency_score = min(100.0, max(0.0, 100.0 - (average_cost * 10)))
            
            return {
                "total_workflows": total_workflows,
                "total_cost": total_cost,
                "average_cost_per_workflow": average_cost,
                "cost_trend": cost_trend,
                "top_cost_components": top_cost_components,
                "cost_efficiency_score": efficiency_score
            }
            
        except Exception as e:
            raise e
    
    def get_workflow_costs_by_time_range(self, start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
        """Get workflow costs within a time range"""
        try:
            costs = self.db.query(
                CostRecord.workflow_id,
                func.sum(CostRecord.cost_value).label('total_cost'),
                func.count(CostRecord.id).label('record_count'),
                func.date(CostRecord.timestamp).label('date')
            ).filter(
                and_(
                    CostRecord.timestamp >= start_date,
                    CostRecord.timestamp <= end_date
                )
            ).group_by(CostRecord.workflow_id, func.date(CostRecord.timestamp))\
             .order_by(func.date(CostRecord.timestamp).desc()).all()
            
            return [
                {
                    "workflow_id": item.workflow_id,
                    "total_cost": float(item.total_cost),
                    "record_count": item.record_count,
                    "date": str(item.date)
                }
                for item in costs
            ]
            
        except Exception as e:
            raise e
    
    def _cache_cost_summary(self, cost_data: Dict[str, Any]) -> None:
        """Cache cost summary in database"""
        try:
            # Check if summary already exists
            existing_summary = self.db.query(CostSummary).filter(
                CostSummary.workflow_id == cost_data["workflow_id"]
            ).first()
            
            breakdown_dict = cost_data["breakdown"].dict() if "breakdown" in cost_data else {}
            insights_list = [insight.dict() for insight in cost_data.get("insights", [])]
            recommendations = CostCalculator.get_cost_recommendations(cost_data.get("insights", []))
            
            if existing_summary:
                # Update existing summary
                existing_summary.total_cost = cost_data["total_cost"]
                existing_summary.agent_cost = cost_data["agent_cost"]
                existing_summary.infrastructure_cost = cost_data["infrastructure_cost"]
                existing_summary.component_breakdown = json.dumps(breakdown_dict)
                existing_summary.cost_insights = json.dumps(insights_list)
                existing_summary.recommendations = json.dumps(recommendations)
                existing_summary.updated_at = datetime.utcnow()
            else:
                # Create new summary
                summary = CostSummary(
                    workflow_id=cost_data["workflow_id"],
                    total_cost=cost_data["total_cost"],
                    agent_cost=cost_data["agent_cost"],
                    infrastructure_cost=cost_data["infrastructure_cost"],
                    component_breakdown=json.dumps(breakdown_dict),
                    cost_insights=json.dumps(insights_list),
                    recommendations=json.dumps(recommendations)
                )
                self.db.add(summary)
            
            self.db.commit()
            
        except Exception as e:
            self.db.rollback()
            raise e
    
    def delete_workflow_costs(self, workflow_id: str) -> bool:
        """Delete all cost records for a workflow"""
        try:
            # Delete cost records
            deleted_records = self.db.query(CostRecord).filter(
                CostRecord.workflow_id == workflow_id
            ).delete()
            
            # Delete cost summary
            self.db.query(CostSummary).filter(
                CostSummary.workflow_id == workflow_id
            ).delete()
            
            self.db.commit()
            return deleted_records > 0
            
        except Exception as e:
            self.db.rollback()
            raise e
