from typing import Dict, Any
from .base_agent import BaseAgent, AgentInput, AgentOutput
from core.services_registry import ServicesRegistry

class QAAgent(BaseAgent):
    def __init__(self, services_registry: ServicesRegistry):
        super().__init__("QA Agent", services_registry)
    
    async def _process_internal(self, input_data: AgentInput) -> AgentOutput:
        """Process generated code using QA testing tool"""
        try:
            workflow_id = input_data.workflow_id
            
            # Retrieve code generation result from memory
            code_result = await self.get_memory(workflow_id, "code_generation_result")
            if not code_result:
                return AgentOutput(
                    success=False,
                    data={},
                    error="No code generation result found in memory"
                )
            
            generated_code = code_result.get("generated_code", {})
            
            # Execute QA testing tool
            tool_result = await self.execute_tool("qa_testing", {"generated_code": generated_code})
            
            if not tool_result.success:
                return AgentOutput(
                    success=False,
                    data={},
                    error=f"QA testing failed: {tool_result.error}"
                )
            
            # Store result in memory
            if workflow_id:
                await self.store_memory(
                    workflow_id=workflow_id,
                    memory_key="qa_testing_result",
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
                error=f"QA Agent processing failed: {str(e)}"
            )
