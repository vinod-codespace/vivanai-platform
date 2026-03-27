from typing import Dict, Any
from .base_agent import BaseAgent, AgentInput, AgentOutput
from core.services_registry import ServicesRegistry

class POAgent(BaseAgent):
    def __init__(self, services_registry: ServicesRegistry):
        super().__init__("PO Agent", services_registry)
    
    async def _process_internal(self, input_data: AgentInput) -> AgentOutput:
        """Process requirement using PO analysis tool"""
        try:
            requirement = input_data.data.get("requirement", "")
            workflow_id = input_data.workflow_id
            
            if not requirement:
                return AgentOutput(
                    success=False,
                    data={},
                    error="No requirement provided"
                )
            
            # Execute PO analysis tool
            tool_result = await self.execute_tool("po_analysis", {"requirement": requirement})
            
            if not tool_result.success:
                return AgentOutput(
                    success=False,
                    data={},
                    error=f"PO analysis failed: {tool_result.error}"
                )
            
            # Store result in memory
            if workflow_id:
                await self.store_memory(
                    workflow_id=workflow_id,
                    memory_key="po_analysis_result",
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
                error=f"PO Agent processing failed: {str(e)}"
            )
