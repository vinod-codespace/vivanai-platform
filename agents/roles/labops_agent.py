from typing import Dict, Any, Optional
from pydantic import BaseModel
from .base_agent import BaseAgent, AgentInput, AgentOutput
from core.services_registry import ServicesRegistry

class LabOpsToolRequest(BaseModel):
    tool_name: str
    tool_input: Dict[str, Any]

class LabOpsAgent(BaseAgent):
    def __init__(self, services_registry: ServicesRegistry):
        super().__init__("LabOps Agent", services_registry)
    
    async def _process_internal(self, input_data: AgentInput) -> AgentOutput:
        """Process QA output and decide infrastructure actions"""
        try:
            workflow_id = input_data.workflow_id
            
            # Retrieve QA result from memory
            qa_result = await self.get_memory(workflow_id, "qa_testing_result")
            if not qa_result:
                return AgentOutput(
                    success=False,
                    data={},
                    error="No QA testing result found in memory"
                )
            
            qa_report = qa_result.get("qa_report", {})
            test_results = qa_report.get("test_results", {})
            
            # Decide infrastructure actions based on QA results
            tool_requests = self._decide_infra_actions(qa_report, test_results)
            
            # Execute tool requests through workflow engine (not directly)
            execution_results = []
            for tool_request in tool_requests:
                # Execute tool with approval check
                tool_result = await self.execute_tool(
                    tool_request.tool_name, 
                    tool_request.tool_input
                )
                
                execution_results.append({
                    "tool_name": tool_request.tool_name,
                    "tool_input": tool_request.tool_input,
                    "success": tool_result.success,
                    "output": tool_result.data,
                    "error": tool_result.error,
                    "execution_time": tool_result.execution_time
                })
                
                # Stop if any tool execution fails
                if not tool_result.success:
                    return AgentOutput(
                        success=False,
                        data={
                            "execution_results": execution_results,
                            "failed_tool": tool_request.tool_name
                        },
                        error=f"Tool execution failed: {tool_result.error}"
                    )
            
            # Store LabOps result in memory
            labops_result = {
                "execution_results": execution_results,
                "environment_id": self._extract_environment_id(execution_results),
                "status": self._determine_overall_status(execution_results)
            }
            
            if workflow_id:
                await self.store_memory(
                    workflow_id=workflow_id,
                    memory_key="labops_result",
                    memory_value=labops_result
                )
            
            return AgentOutput(
                success=True,
                data=labops_result
            )
            
        except Exception as e:
            return AgentOutput(
                success=False,
                data={},
                error=f"LabOps Agent processing failed: {str(e)}"
            )
    
    def _decide_infra_actions(self, qa_report: Dict[str, Any], test_results: Dict[str, Any]) -> list:
        """Decide infrastructure actions based on QA results"""
        tool_requests = []
        
        # Action 1: Provision environment
        if qa_report.get("overall_status") == "PASS":
            tool_requests.append(LabOpsToolRequest(
                tool_name="provision_environment",
                tool_input={
                    "environment_name": "production",
                    "resource_type": "cpu"
                }
            ))
        else:
            tool_requests.append(LabOpsToolRequest(
                tool_name="provision_environment",
                tool_input={
                    "environment_name": "staging",
                    "resource_type": "container"
                }
            ))
        
        # Action 2: Check environment status
        tool_requests.append(LabOpsToolRequest(
            tool_name="check_environment_status",
            tool_input={
                "environment_id": "env-001"
            }
        ))
        
        # Action 3: Handle incidents if there are failures
        if test_results.get("failed", 0) > 0:
            tool_requests.append(LabOpsToolRequest(
                tool_name="incident_handler",
                tool_input={
                    "environment_id": "env-001",
                    "issue_type": "test_failure"
                }
            ))
        
        return tool_requests
    
    def _extract_environment_id(self, execution_results: list) -> Optional[str]:
        """Extract environment ID from execution results"""
        for result in execution_results:
            if result["tool_name"] == "provision_environment" and result["success"]:
                return result["output"].get("environment_id")
        return None
    
    def _determine_overall_status(self, execution_results: list) -> str:
        """Determine overall LabOps status"""
        if not execution_results:
            return "FAILED"
        
        # Find the status check result
        for result in execution_results:
            if result["tool_name"] == "check_environment_status" and result["success"]:
                return result["output"].get("status", "UNKNOWN")
        
        # Default to RUNNING if all executions succeeded
        if all(result["success"] for result in execution_results):
            return "RUNNING"
        
        return "FAILED"
