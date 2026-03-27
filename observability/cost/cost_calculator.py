from typing import Dict, Any, List
from .cost_models import CostRecordCreate, CostInsight, CostBreakdown
import json

class CostCalculator:
    """Mock cost calculator for agent and infrastructure costs"""
    
    # Mock cost rates (units per execution)
    AGENT_COST_RATES = {
        "PO Agent": 1.0,      # 1 unit per execution
        "Dev Agent": 2.0,     # 2 units per execution
        "QA Agent": 1.0,      # 1 unit per execution
        "LabOps Agent": 1.5,  # 1.5 units per execution
        "Chief of Staff Agent": 0.5  # 0.5 units per execution
    }
    
    # Mock infrastructure cost rates
    INFRASTRUCTURE_COST_RATES = {
        "cpu": 1.0,           # 1 unit per CPU operation
        "container": 2.0,     # 2 units per container provision
        "gpu": 10.0,          # 10 units per GPU operation
        "memory": 0.5,        # 0.5 units per memory operation
        "storage": 0.1,       # 0.1 units per storage operation
        "network": 0.2        # 0.2 units per network operation
    }
    
    @classmethod
    def calculate_agent_cost(cls, agent_name: str, execution_time_ms: float = 1000) -> CostRecordCreate:
        """Calculate cost for agent execution"""
        base_rate = cls.AGENT_COST_RATES.get(agent_name, 1.0)
        
        # Adjust cost based on execution time (longer execution = higher cost)
        time_multiplier = max(1.0, execution_time_ms / 1000)  # Base on 1 second
        total_cost = base_rate * time_multiplier
        
        return CostRecordCreate(
            workflow_id="",  # Will be set by caller
            component_type="agent",
            component_name=agent_name,
            cost_value=total_cost,
            cost_unit="units",
            quantity=1,
            unit_cost=base_rate,
            metadata=f"execution_time_ms: {execution_time_ms}, time_multiplier: {time_multiplier:.2f}"
        )
    
    @classmethod
    def calculate_infrastructure_cost(cls, resource_type: str, operation: str = "provision", quantity: int = 1) -> CostRecordCreate:
        """Calculate cost for infrastructure operations"""
        base_rate = cls.INFRASTRUCTURE_COST_RATES.get(resource_type, 1.0)
        
        # Adjust cost based on operation type
        operation_multipliers = {
            "provision": 1.0,
            "check_status": 0.1,  # Status checks are cheaper
            "incident": 2.0,      # Incident handling is more expensive
            "decommission": 0.5,  # Decommissioning is cheaper
            "scale": 1.5          # Scaling operations are moderately expensive
        }
        
        multiplier = operation_multipliers.get(operation, 1.0)
        total_cost = base_rate * quantity * multiplier
        
        return CostRecordCreate(
            workflow_id="",  # Will be set by caller
            component_type="infrastructure",
            component_name=f"{resource_type}_{operation}",
            cost_value=total_cost,
            cost_unit="units",
            quantity=quantity,
            unit_cost=base_rate * multiplier,
            metadata=f"operation: {operation}, quantity: {quantity}, multiplier: {multiplier}"
        )
    
    @classmethod
    def calculate_workflow_cost(cls, workflow_id: str, cost_records: List[CostRecordCreate]) -> Dict[str, Any]:
        """Calculate total workflow cost and breakdown"""
        agent_cost = 0.0
        infrastructure_cost = 0.0
        component_costs = {}
        
        for record in cost_records:
            if record.component_type == "agent":
                agent_cost += record.cost_value
            elif record.component_type == "infrastructure":
                infrastructure_cost += record.cost_value
            
            # Track individual component costs
            component_key = f"{record.component_type}_{record.component_name}"
            component_costs[component_key] = component_costs.get(component_key, 0) + record.cost_value
        
        total_cost = agent_cost + infrastructure_cost
        
        # Generate cost breakdown
        breakdown = CostBreakdown(
            agent_cost=agent_cost,
            infrastructure_cost=infrastructure_cost,
            components=component_costs
        )
        
        # Generate insights
        insights = cls._generate_cost_insights(total_cost, agent_cost, infrastructure_cost, component_costs)
        
        return {
            "workflow_id": workflow_id,
            "total_cost": total_cost,
            "agent_cost": agent_cost,
            "infrastructure_cost": infrastructure_cost,
            "breakdown": breakdown,
            "insights": insights
        }
    
    @classmethod
    def _generate_cost_insights(cls, total_cost: float, agent_cost: float, infra_cost: float, component_costs: Dict[str, float]) -> List[CostInsight]:
        """Generate cost insights and recommendations"""
        insights = []
        
        # High total cost insight
        if total_cost > 10.0:
            insights.append(CostInsight(
                type="high_cost",
                message=f"High total workflow cost detected: {total_cost:.2f} units",
                component="workflow",
                recommendation="Consider optimizing workflow steps or reducing resource usage",
                impact="high"
            ))
        
        # Infrastructure cost analysis
        if infra_cost > agent_cost * 1.5:
            insights.append(CostInsight(
                type="high_cost",
                message="Infrastructure cost significantly higher than agent cost",
                component="infrastructure",
                recommendation="Review infrastructure resource allocation",
                impact="medium"
            ))
        
        # GPU cost analysis
        gpu_cost = component_costs.get("infrastructure_gpu_provision", 0)
        if gpu_cost > 5.0:
            insights.append(CostInsight(
                type="high_cost",
                message=f"High GPU cost detected: {gpu_cost:.2f} units",
                component="gpu",
                recommendation="Consider using CPU resources when possible",
                impact="high"
            ))
        
        # Dev Agent cost analysis
        dev_cost = component_costs.get("agent_Dev Agent", 0)
        if dev_cost > 3.0:
            insights.append(CostInsight(
                type="optimization",
                message=f"Dev Agent cost is elevated: {dev_cost:.2f} units",
                component="Dev Agent",
                recommendation="Consider code optimization or breaking down complex requirements",
                impact="medium"
            ))
        
        # Cost efficiency insight
        if total_cost < 2.0:
            insights.append(CostInsight(
                type="optimization",
                message="Excellent cost efficiency achieved",
                component="workflow",
                recommendation="Current cost structure is optimal",
                impact="low"
            ))
        
        # Container vs VM analysis
        container_cost = component_costs.get("infrastructure_container_provision", 0)
        if container_cost > 0 and infra_cost > 5.0:
            insights.append(CostInsight(
                type="optimization",
                message="Container usage detected with moderate infrastructure cost",
                component="container",
                recommendation="Containers are cost-effective, continue using them",
                impact="low"
            ))
        
        return insights
    
    @classmethod
    def get_cost_recommendations(cls, insights: List[CostInsight]) -> List[str]:
        """Generate actionable recommendations from insights"""
        recommendations = []
        
        for insight in insights:
            recommendations.append(insight.recommendation)
        
        # Add general recommendations based on insights
        high_cost_insights = [i for i in insights if i.type == "high_cost"]
        if len(high_cost_insights) > 2:
            recommendations.append("Multiple high-cost areas detected - comprehensive cost optimization recommended")
        
        gpu_insights = [i for i in insights if i.component == "gpu"]
        if gpu_insights:
            recommendations.append("Consider GPU usage optimization strategies")
        
        agent_insights = [i for i in insights if i.component_type == "agent"]
        if agent_insights:
            recommendations.append("Review agent execution efficiency")
        
        return list(set(recommendations))  # Remove duplicates
