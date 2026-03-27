from typing import Dict, Any
from pydantic import BaseModel
from ..base_tool import BaseTool, ToolInput, ToolOutput
from datetime import datetime
import uuid

class IncidentHandlerInput(BaseModel):
    environment_id: str
    issue_type: str

class IncidentHandlerTool(BaseTool):
    """Tool for handling infrastructure incidents"""
    
    def __init__(self, services_registry):
        super().__init__(
            name="incident_handler",
            services_registry=services_registry
        )
    
    def _get_resource_type(self) -> str:
        """Get the resource type for cost calculation"""
        return "incident"  # Incident handling operations
    
    async def _execute_internal(self, input_data: ToolInput) -> ToolOutput:
        """Execute incident handling"""
        try:
            # Validate input using Pydantic model
            incident_input = IncidentHandlerInput(
                environment_id=input_data.data.get("environment_id", ""),
                issue_type=input_data.data.get("issue_type", "")
            )
            
            if not incident_input.environment_id or not incident_input.issue_type:
                return ToolOutput(
                    success=False,
                    data={
                        "resolution_status": "ESCALATED"
                    },
                    error="environment_id and issue_type are required"
                )
            
            # Simulate incident handling
            # Mock resolution based on issue type
            resolution_status = self._determine_resolution_status(incident_input.issue_type)
            
            incident_result = {
                "incident_id": f"inc-{uuid.uuid4().hex[:8]}",
                "environment_id": incident_input.environment_id,
                "issue_type": incident_input.issue_type,
                "resolution_status": resolution_status,
                "timestamp": datetime.utcnow().isoformat(),
                "resolved_at": datetime.utcnow().isoformat() if resolution_status == "RESOLVED" else None
            }
            
            return ToolOutput(
                success=True,
                data={
                    "resolution_status": resolution_status
                }
            )
            
        except Exception as e:
            return ToolOutput(
                success=False,
                data={
                    "resolution_status": "ESCALATED"
                },
                error=f"Incident handling failed: {str(e)}"
            )
    
    def _determine_resolution_status(self, issue_type: str) -> str:
        """Determine resolution status based on issue type"""
        # Mock resolution logic
        resolvable_issues = [
            "test_failure",
            "performance_degradation", 
            "resource_exhaustion",
            "service_restart"
        ]
        
        escalatable_issues = [
            "database_corruption",
            "network_outage",
            "security_breach",
            "hardware_failure"
        ]
        
        if issue_type in resolvable_issues:
            return "RESOLVED"
        elif issue_type in escalatable_issues:
            return "ESCALATED"
        else:
            # Default to resolved for unknown issues
            return "RESOLVED"
