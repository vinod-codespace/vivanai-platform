from typing import Dict, Any
from pydantic import BaseModel
from ..base_tool import BaseTool, ToolInput, ToolOutput
from datetime import datetime
import uuid

class ProvisionEnvironmentInput(BaseModel):
    environment_name: str
    resource_type: str  # "cpu", "gpu", "container"

class ProvisionEnvironmentTool(BaseTool):
    """Tool for provisioning infrastructure environments"""
    
    def __init__(self, services_registry):
        super().__init__(
            name="provision_environment",
            services_registry=services_registry
        )
        self.input_data = None  # Will be set during execution
    
    def _get_resource_type(self) -> str:
        """Get the resource type for cost calculation"""
        # Determine resource type based on environment configuration
        resource_type = "container"  # Default
        if self.input_data and "resource_type" in self.input_data.data:
            resource_type = self.input_data.data["resource_type"]
        return resource_type
    
    async def _execute_internal(self, input_data: ToolInput) -> ToolOutput:
        """Execute environment provisioning"""
        # Store input_data for cost calculation
        self.input_data = input_data
        try:
            # Validate input using Pydantic model
            env_input = ProvisionEnvironmentInput(
                environment_name=input_data.data.get("environment_name", ""),
                resource_type=input_data.data.get("resource_type", "")
            )
            
            # Validate resource_type
            valid_resource_types = ["cpu", "gpu", "container"]
            if env_input.resource_type not in valid_resource_types:
                return ToolOutput(
                    success=False,
                    data={},
                    error=f"Invalid resource_type. Must be one of: {valid_resource_types}"
                )
            
            # Simulate environment provisioning
            environment_id = f"env-{uuid.uuid4().hex[:8]}"
            
            # Mock provisioning based on resource type
            provisioning_config = self._get_provisioning_config(env_input.resource_type)
            
            provisioning_result = {
                "environment_id": environment_id,
                "environment_name": env_input.environment_name,
                "resource_type": env_input.resource_type,
                "status": "SUCCESS",
                "configuration": provisioning_config,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            return ToolOutput(
                success=True,
                data={
                    "environment_id": environment_id,
                    "status": "SUCCESS"
                }
            )
            
        except Exception as e:
            return ToolOutput(
                success=False,
                data={
                    "environment_id": None,
                    "status": "FAILED"
                },
                error=f"Environment provisioning failed: {str(e)}"
            )
    
    def _get_provisioning_config(self, resource_type: str) -> Dict[str, Any]:
        """Get provisioning configuration based on resource type"""
        configs = {
            "cpu": {
                "cpu_cores": 4,
                "memory_gb": 16,
                "storage_gb": 100,
                "instance_type": "t3.medium"
            },
            "gpu": {
                "cpu_cores": 8,
                "memory_gb": 32,
                "storage_gb": 500,
                "gpu_type": "nvidia-tesla-t4",
                "instance_type": "g4dn.xlarge"
            },
            "container": {
                "cpu_cores": 2,
                "memory_gb": 4,
                "storage_gb": 20,
                "container_runtime": "docker",
                "orchestrator": "kubernetes"
            }
        }
        
        return configs.get(resource_type, configs["cpu"])
