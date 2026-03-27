from typing import Dict, Any
from .base_agent import BaseAgent, AgentInput, AgentOutput
from core.services_registry import ServicesRegistry

class DevAgent(BaseAgent):
    def __init__(self, services_registry: ServicesRegistry):
        super().__init__("Dev Agent", services_registry)
    
    async def _process_internal(self, input_data: AgentInput) -> AgentOutput:
        """Process user story using code generation tool"""
        try:
            workflow_id = input_data.workflow_id
            
            # Retrieve PO analysis result from memory
            po_result = await self.get_memory(workflow_id, "po_analysis_result")
            if not po_result:
                return AgentOutput(
                    success=False,
                    data={},
                    error="No PO analysis result found in memory"
                )
            
            user_story = po_result.get("user_story", {})
            
            # Execute code generation tool
            tool_result = await self.execute_tool("code_generation", {"user_story": user_story})
            
            if not tool_result.success:
                return AgentOutput(
                    success=False,
                    data={},
                    error=f"Code generation failed: {tool_result.error}"
                )
            
            # Store result in memory
            if workflow_id:
                await self.store_memory(
                    workflow_id=workflow_id,
                    memory_key="code_generation_result",
                    memory_value=tool_result.data
                )
            
            return AgentOutput(
                success=True,
                data=tool_result.data
            )
            
        except Exception as e:
            return AgentOutput(
                success=False,
                data={},
                error=f"Dev Agent processing failed: {str(e)}"
            )
