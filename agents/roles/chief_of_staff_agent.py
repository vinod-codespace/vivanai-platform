from typing import Dict, Any, List, Optional
from pydantic import BaseModel
from .base_agent import BaseAgent, AgentInput, AgentOutput
from core.services_registry import ServicesRegistry
from observability.cost.cost_service import CostService

class WorkflowSummary(BaseModel):
    summary: str
    status: str  # "SUCCESS" or "FAILED"
    key_steps: List[str]
    risks: List[str]
    recommendations: List[str]
    total_cost: Optional[float] = None
    cost_breakdown: Optional[Dict[str, Any]] = None
    cost_insights: Optional[List[str]] = None

class ChiefOfStaffInput(BaseModel):
    workflow_id: str
    execution_logs: List[Dict[str, Any]]
    final_output: Dict[str, Any]

class ChiefOfStaffAgent(BaseAgent):
    def __init__(self, services_registry: ServicesRegistry):
        super().__init__("Chief of Staff Agent", services_registry)
    
    async def _process_internal(self, input_data: AgentInput) -> AgentOutput:
        """Analyze workflow execution and generate intelligent summary"""
        try:
            workflow_id = input_data.workflow_id
            
            # Get execution data from input
            chief_input = ChiefOfStaffInput(
                workflow_id=workflow_id,
                execution_logs=input_data.data.get("execution_logs", []),
                final_output=input_data.data.get("final_output", {})
            )
            
            # Generate comprehensive summary
            summary = await self._analyze_workflow(chief_input)
            
            # Add cost information
            cost_summary = await self._add_cost_insights(workflow_id, summary)
            
            # Store summary in memory
            if workflow_id:
                await self.store_memory(
                    workflow_id=workflow_id,
                    memory_key="chief_of_staff_summary",
                    memory_value=cost_summary.dict()
                )
            
            return AgentOutput(
                success=True,
                data=cost_summary.dict()
            )
            
        except Exception as e:
            return AgentOutput(
                success=False,
                data={},
                error=f"Chief of Staff analysis failed: {str(e)}"
            )
    
    async def _analyze_workflow(self, input_data: ChiefOfStaffInput) -> WorkflowSummary:
        """Analyze workflow and generate intelligent summary"""
        
        # Extract key information from logs
        logs = input_data.execution_logs
        final_output = input_data.final_output
        
        # Determine overall status
        status = self._determine_workflow_status(logs)
        
        # Generate summary
        summary_text = self._generate_summary(logs, final_output, status)
        
        # Extract key steps
        key_steps = self._extract_key_steps(logs)
        
        # Identify risks
        risks = self._identify_risks(logs, final_output)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(status, risks, logs)
        
        return WorkflowSummary(
            summary=summary_text,
            status=status,
            key_steps=key_steps,
            risks=risks,
            recommendations=recommendations
        )
    
    def _determine_workflow_status(self, logs: List[Dict[str, Any]]) -> str:
        """Determine overall workflow status"""
        if not logs:
            return "FAILED"
        
        # Check for any failed steps
        failed_steps = [log for log in logs if log.get("status") == "FAILED"]
        if failed_steps:
            return "FAILED"
        
        # Check if all expected steps completed
        expected_agents = ["PO Agent", "Dev Agent", "QA Agent", "LabOps Agent"]
        completed_agents = set()
        
        for log in logs:
            agent = log.get("agent", log.get("agent_name", ""))
            if log.get("status") == "SUCCESS":
                completed_agents.add(agent)
        
        if len(completed_agents) >= len(expected_agents):
            return "SUCCESS"
        elif len(completed_agents) > 0:
            return "PARTIAL"
        else:
            return "FAILED"
    
    def _generate_summary(self, logs: List[Dict[str, Any]], final_output: Dict[str, Any], status: str) -> str:
        """Generate human-readable summary"""
        
        # Extract requirement from logs or output
        requirement = "Unknown requirement"
        for log in logs:
            if log.get("agent") == "PO Agent" and log.get("status") == "SUCCESS":
                requirement = "User requirement processed successfully"
                break
        
        # Extract key results
        code_generated = any(log.get("agent") == "Dev Agent" and log.get("status") == "SUCCESS" for log in logs)
        tests_passed = any(log.get("agent") == "QA Agent" and log.get("status") == "SUCCESS" for log in logs)
        labops_completed = any(log.get("agent") == "LabOps Agent" and log.get("status") == "SUCCESS" for log in logs)
        
        # Build summary
        summary_parts = [f"Workflow {status.lower()}."]
        summary_parts.append(f"Requirement: {requirement}.")
        
        if code_generated:
            summary_parts.append("Code generated successfully.")
        
        if tests_passed:
            summary_parts.append("All tests passed.")
        
        if labops_completed:
            env_status = final_output.get("labops", {}).get("status", "UNKNOWN")
            summary_parts.append(f"Environment provisioned with status: {env_status}.")
        
        # Add LabOps environment info if available
        labops_data = final_output.get("labops", {})
        if labops_data.get("environment_id"):
            summary_parts.append(f"Environment ID: {labops_data['environment_id']}.")
        
        return " ".join(summary_parts)
    
    def _extract_key_steps(self, logs: List[Dict[str, Any]]) -> List[str]:
        """Extract key steps from execution logs"""
        key_steps = []
        
        for log in logs:
            agent = log.get("agent", log.get("agent_name", ""))
            status = log.get("status", "")
            task_name = log.get("task_name", "")
            
            if status == "SUCCESS":
                if agent == "PO Agent":
                    key_steps.append("Requirements analyzed")
                elif agent == "Dev Agent":
                    key_steps.append("Code generated")
                elif agent == "QA Agent":
                    key_steps.append("Tests passed")
                elif agent == "LabOps Agent":
                    key_steps.append("Environment provisioned")
                else:
                    key_steps.append(f"{task_name} completed")
            elif status == "FAILED":
                key_steps.append(f"{task_name} failed")
        
        return key_steps
    
    def _identify_risks(self, logs: List[Dict[str, Any]], final_output: Dict[str, Any]) -> List[str]:
        """Identify potential risks and issues"""
        risks = []
        
        # Check for failed steps
        failed_logs = [log for log in logs if log.get("status") == "FAILED"]
        for log in failed_logs:
            agent = log.get("agent", log.get("agent_name", ""))
            task_name = log.get("task_name", "")
            risks.append(f"Failed step: {task_name} ({agent})")
        
        # Check for missing approvals (mock logic)
        # In real implementation, this would check approval status
        dev_agent_logs = [log for log in logs if log.get("agent") == "Dev Agent"]
        labops_agent_logs = [log for log in logs if log.get("agent") == "LabOps Agent"]
        
        if dev_agent_logs and len(dev_agent_logs) > 0:
            # Mock check - assume approval needed for Dev Agent
            risks.append("Dev Agent approval may be required")
        
        if labops_agent_logs and len(labops_agent_logs) > 0:
            # Mock check - assume approval needed for LabOps Agent
            risks.append("LabOps Agent approval may be required")
        
        # Check for execution delays (mock logic)
        total_time = 0
        for log in logs:
            execution_time = log.get("execution_time", 0)
            if isinstance(execution_time, (int, float)):
                total_time += execution_time
        
        if total_time > 10000:  # 10 seconds in milliseconds
            risks.append("Execution time exceeded threshold")
        
        # Check LabOps environment status
        labops_data = final_output.get("labops", {})
        env_status = labops_data.get("status", "")
        
        if env_status == "FAILED":
            risks.append("Environment provisioning failed")
        elif env_status == "PENDING":
            risks.append("Environment still initializing")
        elif env_status == "UNKNOWN":
            risks.append("Environment status unclear")
        
        # Check for incomplete workflow
        expected_agents = ["PO Agent", "Dev Agent", "QA Agent", "LabOps Agent"]
        completed_agents = set()
        
        for log in logs:
            if log.get("status") == "SUCCESS":
                agent = log.get("agent", log.get("agent_name", ""))
                completed_agents.add(agent)
        
        missing_agents = set(expected_agents) - completed_agents
        if missing_agents:
            risks.append(f"Incomplete workflow: missing {', '.join(missing_agents)}")
        
        return risks
    
    def _generate_recommendations(self, status: str, risks: List[str], logs: List[Dict[str, Any]]) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        if status == "SUCCESS":
            recommendations.append("Ready for deployment")
            
            # Check if all steps were successful
            if len(risks) == 0:
                recommendations.append("Workflow executed optimally")
            else:
                recommendations.append("Review identified risks before production deployment")
        
        elif status == "FAILED":
            recommendations.append("Retry workflow after addressing failures")
            
            # Specific recommendations based on failure patterns
            failed_agents = set()
            for log in logs:
                if log.get("status") == "FAILED":
                    agent = log.get("agent", log.get("agent_name", ""))
                    failed_agents.add(agent)
            
            if "Dev Agent" in failed_agents:
                recommendations.append("Review code generation requirements")
            
            if "QA Agent" in failed_agents:
                recommendations.append("Fix failing tests before retry")
            
            if "LabOps Agent" in failed_agents:
                recommendations.append("Check infrastructure configuration")
        
        elif status == "PARTIAL":
            recommendations.append("Complete remaining workflow steps")
            recommendations.append("Investigate incomplete execution")
        
        # Risk-specific recommendations
        for risk in risks:
            if "approval" in risk.lower():
                recommendations.append("Ensure all required approvals are obtained")
            elif "time" in risk.lower():
                recommendations.append("Optimize workflow performance")
            elif "environment" in risk.lower():
                recommendations.append("Verify infrastructure configuration")
            elif "incomplete" in risk.lower():
                recommendations.append("Complete all workflow steps")
        
        # Remove duplicates while preserving order
        seen = set()
        unique_recommendations = []
        for rec in recommendations:
            if rec not in seen:
                seen.add(rec)
                unique_recommendations.append(rec)
        
        return unique_recommendations
    
    async def _add_cost_insights(self, workflow_id: str, summary: WorkflowSummary) -> WorkflowSummary:
        """Add cost insights to the workflow summary"""
        try:
            cost_service = CostService(self.db)
            cost_data = cost_service.get_workflow_cost(workflow_id, include_breakdown=True, include_insights=True)
            
            if cost_data:
                # Add cost information to summary
                summary.total_cost = cost_data.get("total_cost", 0.0)
                summary.cost_breakdown = cost_data.get("breakdown", {})
                
                # Extract cost insights
                cost_insights = []
                insights = cost_data.get("insights", [])
                recommendations = cost_data.get("recommendations", [])
                
                for insight in insights:
                    cost_insights.append(insight.get("message", ""))
                
                # Add cost insights to recommendations
                all_recommendations = summary.recommendations + cost_insights + recommendations
                
                # Remove duplicates while preserving order
                seen = set()
                unique_recommendations = []
                for rec in all_recommendations:
                    if rec not in seen:
                        seen.add(rec)
                        unique_recommendations.append(rec)
                
                summary.recommendations = unique_recommendations
                summary.cost_insights = cost_insights
            else:
                # No cost data available
                summary.total_cost = 0.0
                summary.cost_breakdown = {}
                summary.cost_insights = ["Cost data not available"]
            
            return summary
            
        except Exception as e:
            # If cost analysis fails, continue without cost data
            summary.total_cost = 0.0
            summary.cost_breakdown = {}
            summary.cost_insights = [f"Cost analysis failed: {str(e)}"]
            return summary
