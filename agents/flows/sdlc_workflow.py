from typing import Dict, Any, List
from sqlalchemy.orm import Session
from pydantic import BaseModel
import asyncio

from agents.roles.po_agent import POAgent
from agents.roles.dev_agent import DevAgent
from agents.roles.qa_agent import QAAgent
from core.approvals.approval_service import ApprovalService
from db.models import Task, TaskStatus, ApprovalStatus

class WorkflowRequest(BaseModel):
    requirement: str

class WorkflowResponse(BaseModel):
    success: bool
    final_result: Dict[str, Any]
    execution_logs: List[Dict[str, Any]]
    error: str = None

class SDLCWorkflow:
    def __init__(self, db: Session):
        self.db = db
        self.po_agent = POAgent()
        self.dev_agent = DevAgent()
        self.qa_agent = QAAgent()
        self.approval_service = ApprovalService(db)
    
    async def execute_workflow(self, request: WorkflowRequest) -> WorkflowResponse:
        """Execute the SDLC workflow: PO → Dev → QA"""
        try:
            # Create main task
            main_task = Task(
                name=f"SDLC Workflow: {request.requirement[:50]}...",
                status=TaskStatus.RUNNING,
                assigned_agent="workflow_orchestrator",
                dependencies=[],
                output={"requirement": request.requirement}
            )
            self.db.add(main_task)
            self.db.commit()
            self.db.refresh(main_task)
            
            execution_logs = []
            workflow_data = {"requirement": request.requirement}
            
            # Step 1: PO Agent
            po_result = await self._execute_po_step(main_task.id, workflow_data)
            if not po_result.success:
                return self._create_error_response(main_task, po_result.error, execution_logs)
            
            execution_logs.append({
                "step": "PO Agent",
                "status": "SUCCESS",
                "output": po_result.data
            })
            workflow_data.update(po_result.data)
            
            # Step 2: Approval Check (required before Dev Agent)
            approval_result = self.approval_service.auto_approve_task(main_task.id)
            execution_logs.append({
                "step": "Approval",
                "status": "SUCCESS",
                "approval_id": approval_result.id,
                "status_value": approval_result.status.value
            })
            
            # Step 3: Dev Agent
            dev_result = await self._execute_dev_step(main_task.id, workflow_data)
            if not dev_result.success:
                return self._create_error_response(main_task, dev_result.error, execution_logs)
            
            execution_logs.append({
                "step": "Dev Agent",
                "status": "SUCCESS",
                "output": dev_result.data
            })
            workflow_data.update(dev_result.data)
            
            # Step 4: QA Agent
            qa_result = await self._execute_qa_step(main_task.id, workflow_data)
            if not qa_result.success:
                return self._create_error_response(main_task, qa_result.error, execution_logs)
            
            execution_logs.append({
                "step": "QA Agent",
                "status": "SUCCESS",
                "output": qa_result.data
            })
            workflow_data.update(qa_result.data)
            
            # Update task as completed
            main_task.status = TaskStatus.COMPLETED
            main_task.output = workflow_data
            self.db.commit()
            
            return WorkflowResponse(
                success=True,
                final_result=workflow_data,
                execution_logs=execution_logs
            )
            
        except Exception as e:
            if 'main_task' in locals():
                main_task.status = TaskStatus.FAILED
                main_task.output = {"error": str(e)}
                self.db.commit()
            
            return WorkflowResponse(
                success=False,
                final_result={},
                execution_logs=execution_logs if 'execution_logs' in locals() else [],
                error=str(e)
            )
    
    async def _execute_po_step(self, task_id: int, workflow_data: Dict[str, Any]) -> Any:
        """Execute PO Agent step"""
        from agents.roles.base_agent import AgentInput
        
        # Create PO task
        po_task = Task(
            name="PO Analysis",
            status=TaskStatus.RUNNING,
            assigned_agent="PO Agent",
            dependencies=[task_id],
            output={}
        )
        self.db.add(po_task)
        self.db.commit()
        self.db.refresh(po_task)
        
        # Execute PO Agent
        input_data = AgentInput(data=workflow_data, task_id=po_task.id)
        result = await self.po_agent.execute_with_logging(input_data, self.db)
        
        # Update task status
        po_task.status = TaskStatus.COMPLETED if result.success else TaskStatus.FAILED
        po_task.output = result.data
        self.db.commit()
        
        return result
    
    async def _execute_dev_step(self, task_id: int, workflow_data: Dict[str, Any]) -> Any:
        """Execute Dev Agent step"""
        from agents.roles.base_agent import AgentInput
        
        # Create Dev task
        dev_task = Task(
            name="Development",
            status=TaskStatus.RUNNING,
            assigned_agent="Dev Agent",
            dependencies=[task_id],
            output={}
        )
        self.db.add(dev_task)
        self.db.commit()
        self.db.refresh(dev_task)
        
        # Execute Dev Agent
        input_data = AgentInput(data=workflow_data, task_id=dev_task.id)
        result = await self.dev_agent.execute_with_logging(input_data, self.db)
        
        # Update task status
        dev_task.status = TaskStatus.COMPLETED if result.success else TaskStatus.FAILED
        dev_task.output = result.data
        self.db.commit()
        
        return result
    
    async def _execute_qa_step(self, task_id: int, workflow_data: Dict[str, Any]) -> Any:
        """Execute QA Agent step"""
        from agents.roles.base_agent import AgentInput
        
        # Create QA task
        qa_task = Task(
            name="Quality Assurance",
            status=TaskStatus.RUNNING,
            assigned_agent="QA Agent",
            dependencies=[task_id],
            output={}
        )
        self.db.add(qa_task)
        self.db.commit()
        self.db.refresh(qa_task)
        
        # Execute QA Agent
        input_data = AgentInput(data=workflow_data, task_id=qa_task.id)
        result = await self.qa_agent.execute_with_logging(input_data, self.db)
        
        # Update task status
        qa_task.status = TaskStatus.COMPLETED if result.success else TaskStatus.FAILED
        qa_task.output = result.data
        self.db.commit()
        
        return result
    
    def _create_error_response(self, task: Task, error: str, logs: List[Dict]) -> WorkflowResponse:
        """Create error response and update task status"""
        task.status = TaskStatus.FAILED
        task.output = {"error": error}
        self.db.commit()
        
        return WorkflowResponse(
            success=False,
            final_result={},
            execution_logs=logs,
            error=error
        )
