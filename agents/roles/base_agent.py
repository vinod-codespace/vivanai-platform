from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, List
from pydantic import BaseModel
import time
import uuid

from tools.base_tool import BaseTool, ToolInput, ToolOutput
from core.services_registry import ServicesRegistry
from observability.cost.cost_service import CostService

class AgentInput(BaseModel):
    data: Dict[str, Any]
    workflow_id: Optional[str] = None
    task_id: Optional[int] = None
    organization_id: Optional[str] = None

class AgentOutput(BaseModel):
    success: bool
    data: Dict[str, Any]
    error: Optional[str] = None
    execution_time: Optional[float] = None

class BaseAgent(ABC):
    """Base class for all AI agents with proper architectural boundaries"""
    
    def __init__(self, name: str, services_registry: ServicesRegistry):
        self.name = name
        self.agent_id = str(uuid.uuid4())
        self.services_registry = services_registry
        
        # Use services registry for all operations
        self.memory_service = services_registry.get_memory_service()
        self.logging_service = services_registry.get_logging_service()
        self.approval_service = services_registry.get_approval_service()
        self.cost_service = None  # Will be initialized when needed
    
    def get_cost_service(self) -> CostService:
        """Lazy initialization of cost service through services registry"""
        if self.cost_service is None:
            # Get database through services registry
            db = self.services_registry.get_db_session()
            self.cost_service = CostService(db)
        return self.cost_service
    
    def log_execution_cost(self, workflow_id: str, execution_time_ms: float):
        """Log cost for agent execution with proper error handling"""
        try:
            cost_service = self.get_cost_service()
            cost_service.log_agent_cost(workflow_id, self.name, execution_time_ms)
        except Exception as e:
            # Cost logging should not break agent execution
            self.logging_service.create_agent_log(
                workflow_id=workflow_id,
                agent_name=self.name,
                action="cost_logging",
                status="FAILED",
                metadata={"error": str(e)}
            )
    
    async def process(self, input_data: AgentInput) -> AgentOutput:
        """Process the input and return output with cost tracking and logging"""
        start_time = time.time()
        
        try:
            # Log agent execution start
            self.logging_service.create_agent_log(
                workflow_id=input_data.workflow_id,
                agent_name=self.name,
                action="process_start",
                status="RUNNING",
                task_id=input_data.task_id
            )
            
            # Execute the actual processing
            result = await self._process_internal(input_data)
            
            # Calculate execution time and log cost
            execution_time_ms = (time.time() - start_time) * 1000
            if input_data.workflow_id:
                self.log_execution_cost(input_data.workflow_id, execution_time_ms)
            
            # Log successful execution
            self.logging_service.create_agent_log(
                workflow_id=input_data.workflow_id,
                agent_name=self.name,
                action="process_complete",
                status="SUCCESS",
                duration=int(execution_time_ms),
                task_id=input_data.task_id
            )
            
            # Add execution time to result
            result.execution_time = execution_time_ms
            return result
            
        except Exception as e:
            # Still log cost even on failure
            execution_time_ms = (time.time() - start_time) * 1000
            if input_data.workflow_id:
                self.log_execution_cost(input_data.workflow_id, execution_time_ms)
            
            # Log failed execution
            self.logging_service.create_agent_log(
                workflow_id=input_data.workflow_id,
                agent_name=self.name,
                action="process_failed",
                status="FAILED",
                duration=int(execution_time_ms),
                task_id=input_data.task_id,
                metadata={"error": str(e)}
            )
            
            return AgentOutput(
                success=False,
                data={},
                error=str(e),
                execution_time=execution_time_ms
            )
    
    @abstractmethod
    async def _process_internal(self, input_data: AgentInput) -> AgentOutput:
        """Internal processing method to be implemented by subclasses"""
        pass
    
    async def execute_tool(self, tool_name: str, input_data: Dict[str, Any]) -> ToolOutput:
        """Execute a tool with proper approval, logging, and error handling"""
        try:
            # Get services through registry
            approval_service = self.services_registry.get_approval_service()
            logging_service = self.services_registry.get_logging_service()
            
            # Get tool from registry
            tool_registry = self.services_registry.create_tool_registry()
            tool = tool_registry.get_tool(tool_name)
            if not tool:
                logging_service.create_agent_log(
                    workflow_id=input_data.get("workflow_id"),
                    agent_name=self.name,
                    action="tool_not_found",
                    status="FAILED",
                    metadata={"tool_name": tool_name}
                )
                return ToolOutput(
                    success=False,
                    data={},
                    error=f"Tool '{tool_name}' not found"
                )
            
            # Check approval before execution
            if input_data.get("task_id"):
                approval_result = approval_service.check_tool_approval(
                    task_id=input_data["task_id"],
                    action_name=tool_name,
                    required_role=getattr(tool, 'required_role', 'user')
                )
                
                if not approval_result.approved:
                    logging_service.create_agent_log(
                        workflow_id=input_data.get("workflow_id"),
                        agent_name=self.name,
                        action="tool_not_approved",
                        status="FAILED",
                        metadata={
                            "tool_name": tool_name,
                            "approval_status": approval_result.status.value
                        }
                    )
                    return ToolOutput(
                        success=False,
                        data={},
                        error=f"Tool '{tool_name}' not approved: {approval_result.status.value}"
                    )
            
            # Create tool input with proper workflow_id
            tool_input = ToolInput(
                data=input_data,
                workflow_id=input_data.get("workflow_id"),
                task_id=input_data.get("task_id"),
                agent_name=self.name
            )
            
            # Execute tool with approval check
            result = await tool.execute_with_approval_check(
                tool_input,
                self.services_registry.get_db_session(),
                approval_service,
                self.memory_service
            )
            
            # Log tool execution
            logging_service.create_agent_log(
                workflow_id=input_data.get("workflow_id"),
                agent_name=self.name,
                action=f"tool_execution_{tool_name}",
                status="SUCCESS" if result.success else "FAILED",
                task_id=input_data.get("task_id"),
                metadata={
                    "tool_name": tool_name,
                    "success": result.success,
                    "execution_time": result.execution_time
                }
            )
            
            return result
            
        except Exception as e:
            # Log tool execution error
            logging_service.create_agent_log(
                workflow_id=input_data.get("workflow_id"),
                agent_name=self.name,
                action=f"tool_execution_error_{tool_name}",
                status="FAILED",
                task_id=input_data.get("task_id"),
                metadata={"tool_name": tool_name, "error": str(e)}
            )
            
            return ToolOutput(
                success=False,
                data={},
                error=f"Tool execution failed: {str(e)}"
            )
    
    async def get_memory(self, workflow_id: str, memory_key: str) -> Optional[Dict[str, Any]]:
        """Get memory value with proper error handling"""
        try:
            return await self.memory_service.get_memory(workflow_id, memory_key)
        except Exception as e:
            self.logging_service.create_agent_log(
                workflow_id=workflow_id,
                agent_name=self.name,
                action="memory_retrieval_failed",
                status="FAILED",
                metadata={"memory_key": memory_key, "error": str(e)}
            )
            return None
    
    async def store_memory(
        self, 
        workflow_id: str, 
        memory_key: str, 
        memory_value: Dict[str, Any],
        expires_in_hours: Optional[int] = None
    ):
        """Store data in workflow memory"""
        try:
            memory_service = self.services_registry.get_memory_service()
            memory_service.store(
                workflow_id=workflow_id,
                agent_name=self.name,
                step_name="agent_execution",
                memory_key=memory_key,
                memory_value=memory_value,
                expires_in_hours=expires_in_hours
            )
        except Exception:
            pass  # Silently handle memory errors
    
    async def execute_with_logging(self, input_data: AgentInput) -> AgentOutput:
        """Execute with logging and observability"""
        start_time = time.time()
        
        try:
            # Get logging service through registry
            logging_service = self.services_registry.get_logging_service()
            
            # Create log entry through service
            log_entry = logging_service.create_agent_log(
                workflow_id=input_data.workflow_id or "unknown",
                agent_name=self.name,
                action="process",
                status="RUNNING",
                task_id=input_data.task_id,
                step_name=f"agent_execution_{self.name}",
                metadata={"input_data": input_data.data}
            )
            
            # Execute the process
            result = await self.process(input_data)
            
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
            
            return result
            
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            
            try:
                logging_service = self.services_registry.get_logging_service()
                log_entry = logging_service.create_agent_log(
                    workflow_id=input_data.workflow_id or "unknown",
                    agent_name=self.name,
                    action="process",
                    status="FAILURE",
                    task_id=input_data.task_id,
                    step_name=f"agent_execution_{self.name}",
                    duration=int(execution_time),
                    metadata={"error": str(e)}
                )
            except Exception:
                pass  # Silently handle logging errors
            
            return AgentOutput(
                success=False,
                data={},
                error=str(e),
                execution_time=execution_time
            )
