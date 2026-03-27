from typing import Dict, Any
from pydantic import BaseModel
from ..base_tool import BaseTool, ToolInput, ToolOutput
from datetime import datetime
import uuid

class CheckEnvironmentStatusInput(BaseModel):
    environment_id: str

class CheckEnvironmentStatusTool(BaseTool):
    """Tool for checking environment status"""
    
    def __init__(self, services_registry):
        super().__init__(
            name="check_environment_status",
            services_registry=services_registry
        )
    
    def _get_resource_type(self) -> str:
        """Get the resource type for cost calculation"""
        return "container"  # Status checks are typically container operations
    
    async def _execute_internal(self, input_data: ToolInput) -> ToolOutput:
        """Execute environment status check"""
        try:
            # Validate input using Pydantic model
            status_input = CheckEnvironmentStatusInput(
                environment_id=input_data.data.get("environment_id", "")
            )
            
            if not status_input.environment_id:
                return ToolOutput(
                    success=False,
                    data={
                        "status": "FAILED"
                    },
                    error="environment_id is required"
                )
            
            # Simulate environment status check
            # Mock status based on environment_id pattern
            if "prod" in status_input.environment_id.lower():
                environment_status = "RUNNING"
            elif "staging" in status_input.environment_id.lower():
                environment_status = "PENDING"
            elif "test" in status_input.environment_id.lower():
                environment_status = "RUNNING"
            else:
                # Random status for other environments
                import random
                environment_status = random.choice(["RUNNING", "PENDING", "FAILED"])
            
            status_result = {
                "environment_id": status_input.environment_id,
                "status": environment_status,
                "timestamp": datetime.utcnow().isoformat(),
                "last_checked": datetime.utcnow().isoformat()
            }
            
            return ToolOutput(
                success=True,
                data={
                    "status": environment_status
                }
            )
            
        except Exception as e:
            return ToolOutput(
                success=False,
                data={
                    "status": "FAILED"
                },
                error=f"Environment status check failed: {str(e)}"
            )
