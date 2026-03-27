from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from pydantic import BaseModel
import time
import uuid
from core.services_registry import ServicesRegistry
from observability.cost.cost_service import CostService

class ToolInput(BaseModel):
    data: Dict[str, Any]
    workflow_id: Optional[str] = None
    task_id: Optional[int] = None
    agent_name: Optional[str] = None

class ToolOutput(BaseModel):
    success: bool
    data: Dict[str, Any]
    error: Optional[str] = None
    execution_time: Optional[float] = None

class BaseTool(ABC):
    """Base class for all tools with cost tracking"""
    
    def __init__(self, name: str, services_registry: ServicesRegistry):
        self.name = name
        self.services_registry = services_registry
        self.db = services_registry.get_db_session()
        self.cost_service = None  # Will be initialized when needed
    
    def get_cost_service(self) -> CostService:
        """Lazy initialization of cost service"""
        if self.cost_service is None:
            self.cost_service = CostService(self.db)
        return self.cost_service
    
    def log_execution_cost(self, workflow_id: str, resource_type: str, operation: str = "execute", quantity: int = 1):
        """Log cost for tool execution"""
        try:
            cost_service = self.get_cost_service()
            cost_service.log_infrastructure_cost(workflow_id, resource_type, operation, quantity)
        except Exception as e:
            # Cost logging should not break tool execution
            print(f"Warning: Failed to log cost for {self.name}: {str(e)}")
    
    async def execute(self, input_data: ToolInput) -> ToolOutput:
        """Execute the tool with mandatory approval check and cost tracking"""
        start_time = time.time()
        
        try:
            # ✅ CRITICAL FIX: Enforce approval check before execution
            if not self._check_approval(input_data):
                return ToolOutput(
                    success=False,
                    data={},
                    error=f"Tool '{self.name}' execution not approved"
                )
            
            # Execute the actual tool
            result = await self._execute_internal(input_data)
            
            # Calculate execution time and log cost
            execution_time_ms = (time.time() - start_time) * 1000
            if input_data.workflow_id:
                # Log infrastructure cost based on tool type
                resource_type = self._get_resource_type()
                self.log_execution_cost(input_data.workflow_id, resource_type, "execute", 1)
            
            return result
            
        except Exception as e:
            # Still log cost even on failure
            if input_data.workflow_id:
                resource_type = self._get_resource_type()
                self.log_execution_cost(input_data.workflow_id, resource_type, "failed", 1)
            
            return ToolOutput(
                success=False,
                data={},
                error=str(e)
            )
    
    def _check_approval(self, input_data: ToolInput) -> bool:
        """Check if tool execution is approved (to be implemented by subclasses)"""
        # Default implementation - tools should override this
        # For now, return True for non-critical tools
        critical_tools = ["provision_environment", "incident_handler", "scale_resources"]
        if self.name in critical_tools:
            # Critical tools require approval
            return self._get_approval_status(input_data)
        return True
    
    def _get_approval_status(self, input_data: ToolInput) -> bool:
        """Get approval status from control plane"""
        try:
            control_plane = self.services_registry.get_control_plane()
            validation_result = control_plane.validate_tool_execution(
                tool_name=self.name,
                required_role=getattr(self, 'required_role', 'user'),
                task_id=input_data.task_id,
                workflow_id=input_data.workflow_id
            )
            return validation_result["approved"]
        except Exception:
            # If approval check fails, deny execution for safety
            return False
    
    @abstractmethod
    async def _execute_internal(self, input_data: ToolInput) -> ToolOutput:
        """Internal execution method to be implemented by subclasses"""
        pass
    
    def _get_resource_type(self) -> str:
        """Get the resource type for cost calculation"""
        # Default implementation - can be overridden by subclasses
        return "generic"
    
    async def execute_with_approval_check(
        self, 
        input_data: ToolInput, 
        db_session,
        approval_service,
        memory_service
    ) -> ToolOutput:
        """Execute tool with approval validation and logging"""
        start_time = time.time()
        
        # Check approval before execution
        if input_data.task_id:
            approval_result = approval_service.check_tool_approval(
                task_id=input_data.task_id,
                action_name=self.name,
                required_role=self.required_role
            )
            
            if not approval_result.approved:
                return ToolOutput(
                    success=False,
                    data={},
                    error=f"Tool execution not approved: {approval_result.status.value}"
                )
        
        # Create log entry through logging service
        from core.logging_service import LoggingService
        logging_service = LoggingService(db_session)
        
        log_entry = logging_service.create_agent_log(
            workflow_id=input_data.workflow_id,
            agent_name=input_data.agent_name or "unknown",
            action=f"tool_{self.name}",
            status="RUNNING",
            task_id=input_data.task_id,
            step_name=f"tool_execution_{self.name}",
            metadata={
                "tool_name": self.name,
                "input_data": input_data.data,
                "required_role": self.required_role
            }
        )
        
        try:
            # Execute the tool
            result = await self.execute(input_data)
            
            # Calculate execution time
            execution_time = (time.time() - start_time) * 1000  # in milliseconds
            
            # Update log entry through service
            logging_service.update_log_status(
                log_entry=log_entry,
                status="SUCCESS" if result.success else "FAILURE",
                duration=int(execution_time),
                metadata_updates={
                    "output_data": result.data,
                    "execution_time": execution_time
                }
            )
            
            if result.error:
                logging_service.update_log_status(
                    log_entry=log_entry,
                    status="FAILURE",
                    metadata_updates={"error": result.error}
                )
            
            # Update result with execution time
            result.execution_time = execution_time
            
            # Store result in workflow memory through service
            if result.success and input_data.workflow_id and memory_service:
                memory_service.store(
                    workflow_id=input_data.workflow_id,
                    agent_name=input_data.agent_name or "unknown",
                    step_name=self.name,
                    memory_key=f"{input_data.agent_name or 'unknown'}_{self.name}_output",
                    memory_value=result.data
                )
            
            return result
            
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            
            logging_service.update_log_status(
                log_entry=log_entry,
                status="FAILURE",
                duration=int(execution_time),
                metadata_updates={"error": str(e)}
            )
            
            return ToolOutput(
                success=False,
                data={},
                error=f"Tool execution failed: {str(e)}",
                execution_time=execution_time
            )

class ToolRegistry:
    """Registry for managing available tools"""
    
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
    
    def register_tool(self, tool: BaseTool):
        """Register a tool in the registry"""
        self._tools[tool.name] = tool
    
    def get_tool(self, name: str) -> Optional[BaseTool]:
        """Get a tool by name"""
        return self._tools.get(name)
    
    def list_tools(self) -> Dict[str, BaseTool]:
        """List all registered tools"""
        return self._tools.copy()
