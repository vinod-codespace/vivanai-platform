from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from pydantic import BaseModel
import asyncio
import uuid

from agents.roles.po_agent import POAgent
from agents.roles.dev_agent import DevAgent
from agents.roles.qa_agent import QAAgent
from agents.roles.labops_agent import LabOpsAgent
from agents.roles.chief_of_staff_agent import ChiefOfStaffAgent
from core.services_registry import ServicesRegistry
from state.task_state import TaskStateManager, TaskStatus
from memory.memory_service import MemoryService
from db.models import Task

class WorkflowRequest(BaseModel):
    requirement: str
    organization_id: Optional[str] = None  # Add organization context

class WorkflowResponse(BaseModel):
    success: bool
    final_result: Dict[str, Any]
    execution_logs: List[Dict[str, Any]]
    workflow_id: str
    error: str = None
    chief_of_staff_summary: Optional[Dict[str, Any]] = None
    # ✅ ADDED: Include LabOps data and structured response
    labops: Optional[Dict[str, Any]] = None
    organization_id: Optional[str] = None

class DAGWorkflow:
    """DAG-based workflow execution engine"""
    
    def __init__(self, db: Session):
        self.db = db
        self.services_registry = ServicesRegistry()
        self.services_registry.set_db_session(db)
        
        self.state_manager = TaskStateManager(db)
        self.memory_service = self.services_registry.get_memory_service()
        self.control_plane = self.services_registry.get_control_plane()
        
        # Initialize agents with services registry
        self.po_agent = POAgent(self.services_registry)
        self.dev_agent = DevAgent(self.services_registry)
        self.qa_agent = QAAgent(self.services_registry)
        self.labops_agent = LabOpsAgent(self.services_registry)
        self.chief_of_staff_agent = ChiefOfStaffAgent(self.services_registry)
    
    async def execute_workflow(self, request: WorkflowRequest) -> WorkflowResponse:
        """Execute the DAG-based SDLC workflow"""
        workflow_id = str(uuid.uuid4())
        execution_logs = []
        
        try:
            # Create workflow tasks with dependencies
            tasks = await self._create_workflow_tasks(workflow_id, request.requirement, request.organization_id or "default_org")
            
            # Execute workflow until completion
            final_result = await self._execute_dag_workflow(workflow_id, execution_logs)
            
            # ✅ ADDED: Generate Chief of Staff summary
            chief_summary = await self._generate_chief_of_staff_summary(workflow_id, execution_logs, final_result)
            
            # ✅ ADDED: Extract LabOps data from final result
            labops_data = {
                "environment_id": final_result.get("environment_id"),
                "status": final_result.get("status", "UNKNOWN"),
                "resource_type": final_result.get("resource_type"),
                "created_at": final_result.get("created_at")
            }
            
            return WorkflowResponse(
                success=True,
                final_result=final_result,
                execution_logs=execution_logs,
                workflow_id=workflow_id,
                chief_of_staff_summary=chief_summary,
                labops=labops_data,
                organization_id=request.organization_id
            )
            
        except Exception as e:
            return WorkflowResponse(
                success=False,
                final_result={},
                execution_logs=execution_logs,
                workflow_id=workflow_id,
                error=str(e),
                organization_id=request.organization_id
            )
    
    async def _create_workflow_tasks(self, workflow_id: str, requirement: str, organization_id: str = "default_org") -> List[Task]:
        """Create workflow tasks with DAG dependencies"""
        tasks = []
        
        # Task 1: PO Analysis (no dependencies)
        po_task = self.state_manager.create_task(
            workflow_id=workflow_id,
            name="PO Analysis",
            assigned_agent="PO Agent",
            dependencies=[],
            step_order=1,
            organization_id=organization_id
        )
        tasks.append(po_task)
        
        # Task 2: Development (depends on PO Analysis)
        dev_task = self.state_manager.create_task(
            workflow_id=workflow_id,
            name="Development",
            assigned_agent="Dev Agent",
            dependencies=[po_task.id],
            step_order=2,
            organization_id=organization_id
        )
        tasks.append(dev_task)
        
        # Task 3: QA Testing (depends on Development)
        qa_task = self.state_manager.create_task(
            workflow_id=workflow_id,
            name="QA Testing",
            assigned_agent="QA Agent",
            dependencies=[dev_task.id],
            step_order=3,
            organization_id=organization_id
        )
        tasks.append(qa_task)
        
        # Task 4: LabOps (depends on QA Testing)
        labops_task = self.state_manager.create_task(
            workflow_id=workflow_id,
            name="LabOps",
            assigned_agent="LabOps Agent",
            dependencies=[qa_task.id],
            step_order=4,
            organization_id=organization_id
        )
        tasks.append(labops_task)
        
        # Store requirement in memory
        self.memory_service.store(
            workflow_id=workflow_id,
            agent_name="system",
            step_name="initialization",
            memory_key="initial_requirement",
            memory_value={"requirement": requirement}
        )
        
        return tasks
    
    async def _execute_dag_workflow(self, workflow_id: str, execution_logs: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Execute workflow using DAG-based scheduling"""
        max_iterations = 100  # Prevent infinite loops
        iteration = 0
        
        while not self.state_manager.is_workflow_completed(workflow_id) and iteration < max_iterations:
            iteration += 1
            
            # Get ready tasks (dependencies completed)
            ready_tasks = self.state_manager.get_ready_tasks(workflow_id)
            
            if not ready_tasks:
                # No ready tasks, check if workflow is stuck
                workflow_status = self.state_manager.get_workflow_status(workflow_id)
                if workflow_status["ready_tasks"] == 0:
                    raise Exception("Workflow stuck: no ready tasks available")
                
                # Wait a bit and check again
                await asyncio.sleep(0.1)
                continue
            
            # Execute ready tasks
            for task in ready_tasks:
                await self._execute_task(task, workflow_id, execution_logs)
        
        # Get final result from memory
        labops_result = self.memory_service.retrieve(workflow_id, "labops_result")
        if labops_result:
            final_result = labops_result
        else:
            # Fallback: collect all task outputs
            final_result = {"workflow_completed": True}
            tasks = self.state_manager.get_workflow_tasks(workflow_id)
            for task in tasks:
                if task.output:
                    final_result[f"task_{task.id}"] = task.output
        
        # Generate Chief of Staff summary
        chief_summary = await self._generate_chief_of_staff_summary(
            workflow_id, 
            final_result, 
            execution_logs
        )
        
        return WorkflowResponse(
            success=True,
            final_result=final_result,
            execution_logs=execution_logs,
            workflow_id=workflow_id,
            chief_of_staff_summary=chief_summary
        )
    
    async def _execute_task(self, task: Task, workflow_id: str, execution_logs: List[Dict[str, Any]]):
        """Execute a single task with control plane validation"""
        try:
            # Transition to RUNNING
            self.state_manager.transition_state(task.id, TaskStatus.RUNNING)
            
            # Get initial requirement from memory
            requirement_data = self.memory_service.retrieve(workflow_id, "initial_requirement")
            
            # Create agent input
            from agents.roles.base_agent import AgentInput
            agent_input = AgentInput(
                data=requirement_data or {},
                workflow_id=workflow_id,
                task_id=task.id
            )
            
            # Execute based on agent type
            agent = None
            tools_to_execute = []
            
            if task.assigned_agent == "PO Agent":
                agent = self.po_agent
                tools_to_execute = [("po_analysis", "product_owner")]
            elif task.assigned_agent == "Dev Agent":
                agent = self.dev_agent
                tools_to_execute = [("code_generation", "developer")]
            elif task.assigned_agent == "QA Agent":
                agent = self.qa_agent
                tools_to_execute = [("qa_testing", "qa_engineer")]
            elif task.assigned_agent == "LabOps Agent":
                agent = self.labops_agent
                tools_to_execute = [
                    ("provision_environment", "labops_engineer"),
                    ("check_environment_status", "labops_engineer"),
                    ("incident_handler", "labops_engineer")
                ]
            
            if not agent:
                raise Exception(f"Unknown agent: {task.assigned_agent}")
            
            # CONTROL PLANE VALIDATION - Critical fix
            validation_result = self.control_plane.pre_execution_check(
                task=task,
                agent_name=task.assigned_agent,
                workflow_id=workflow_id,
                tools_to_execute=tools_to_execute
            )
            
            if not validation_result["approved"]:
                raise Exception(f"Control plane validation failed: {validation_result['reason']}")
            
            # Execute agent with logging
            result = await agent.execute_with_logging(agent_input)
            
            # Update task state
            if result.success:
                self.state_manager.transition_state(task.id, TaskStatus.COMPLETED, result.data)
                execution_logs.append({
                    "task_id": task.id,
                    "task_name": task.name,
                    "agent": task.assigned_agent,
                    "status": "SUCCESS",
                    "execution_time": result.execution_time
                })
            else:
                self.state_manager.transition_state(task.id, TaskStatus.FAILED, {"error": result.error})
                execution_logs.append({
                    "task_id": task.id,
                    "task_name": task.name,
                    "agent": task.assigned_agent,
                    "status": "FAILED",
                    "error": result.error
                })
        
        except Exception as e:
            # Mark task as failed
            self.state_manager.transition_state(task.id, TaskStatus.FAILED, {"error": str(e)})
            execution_logs.append({
                "task_id": task.id,
                "task_name": task.name,
                "agent": task.assigned_agent,
                "status": "FAILED",
                "error": str(e)
            })
    
    def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        """Get detailed workflow status"""
        return self.state_manager.get_workflow_status(workflow_id)
    
    def get_workflow_logs(self, workflow_id: str) -> List[Dict[str, Any]]:
        """Get workflow execution logs through logging service"""
        logging_service = self.services_registry.get_logging_service()
        return logging_service.get_workflow_logs(workflow_id)
    
    async def _generate_chief_of_staff_summary(
        self, 
        workflow_id: str, 
        execution_logs: List[Dict[str, Any]], 
        final_result: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Generate Chief of Staff summary after workflow completion"""
        try:
            from agents.roles.base_agent import AgentInput
            
            # Create input for Chief of Staff agent
            chief_input = AgentInput(
                data={
                    "execution_logs": execution_logs,
                    "final_output": final_result
                },
                workflow_id=workflow_id
            )
            
            # Execute Chief of Staff analysis
            summary_result = await self.chief_of_staff_agent.process(chief_input)
            
            if summary_result.success:
                return summary_result.data
            else:
                # Fallback summary if Chief of Staff fails
                return {
                    "summary": "Workflow completed with mixed results",
                    "status": "COMPLETED" if all(log.get("status") == "SUCCESS" for log in execution_logs) else "PARTIAL",
                    "key_steps": [log.get("agent_name", "Unknown") for log in execution_logs],
                    "risks": ["Chief of Staff analysis failed"],
                    "recommendations": ["Review workflow logs for detailed analysis"]
                }
                
        except Exception as e:
            # Return minimal summary on error
            return {
                "summary": f"Workflow completed (analysis error: {str(e)})",
                "status": "SUCCESS" if any(log.get("status") == "SUCCESS" for log in execution_logs) else "FAILED",
                "key_steps": ["Workflow completed"],
                "risks": ["Analysis error occurred"],
                "recommendations": ["Check workflow logs manually"]
            }
