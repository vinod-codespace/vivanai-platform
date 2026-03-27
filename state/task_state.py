from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from enum import Enum
from db.models import Task, TaskStatus
import uuid

class TaskStateTransition(Enum):
    """Valid state transitions"""
    PENDING_TO_RUNNING = (TaskStatus.PENDING, TaskStatus.RUNNING)
    RUNNING_TO_COMPLETED = (TaskStatus.RUNNING, TaskStatus.COMPLETED)
    RUNNING_TO_FAILED = (TaskStatus.RUNNING, TaskStatus.FAILED)
    FAILED_TO_PENDING = (TaskStatus.FAILED, TaskStatus.PENDING)
    
    @classmethod
    def is_valid_transition(cls, from_status: TaskStatus, to_status: TaskStatus) -> bool:
        """Check if state transition is valid"""
        valid_transitions = [
            (TaskStatus.PENDING, TaskStatus.RUNNING),
            (TaskStatus.RUNNING, TaskStatus.COMPLETED),
            (TaskStatus.RUNNING, TaskStatus.FAILED),
            (TaskStatus.FAILED, TaskStatus.PENDING),
        ]
        return (from_status, to_status) in valid_transitions

class TaskStateManager:
    """Manages task state transitions and DAG execution"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_task(
        self, 
        workflow_id: str,
        name: str,
        assigned_agent: str,
        dependencies: List[int] = None,
        step_order: int = 0,
        organization_id: str = "default_org"
    ) -> Task:
        """Create a new task"""
        task = Task(
            workflow_id=workflow_id,
            name=name,
            status=TaskStatus.PENDING,
            assigned_agent=assigned_agent,
            dependencies=dependencies or [],
            step_order=step_order,
            organization_id=organization_id
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task
    
    def transition_state(self, task_id: int, new_status: TaskStatus, output: Dict[str, Any] = None) -> bool:
        """Transition task to new state"""
        task = self.db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return False
        
        # Validate state transition
        if not TaskStateTransition.is_valid_transition(task.status, new_status):
            raise ValueError(f"Invalid state transition from {task.status} to {new_status}")
        
        # Update task
        task.status = new_status
        if output:
            task.output = output
        
        self.db.commit()
        return True
    
    def get_ready_tasks(self, workflow_id: str) -> List[Task]:
        """Get tasks that are ready to execute (dependencies completed)"""
        # Get all pending tasks for the workflow
        pending_tasks = self.db.query(Task).filter(
            Task.workflow_id == workflow_id,
            Task.status == TaskStatus.PENDING
        ).all()
        
        ready_tasks = []
        for task in pending_tasks:
            if self._are_dependencies_completed(task):
                ready_tasks.append(task)
        
        # Sort by step_order
        ready_tasks.sort(key=lambda t: t.step_order)
        return ready_tasks
    
    def _are_dependencies_completed(self, task: Task) -> bool:
        """Check if all task dependencies are completed"""
        if not task.dependencies:
            return True
        
        for dep_id in task.dependencies:
            dep_task = self.db.query(Task).filter(Task.id == dep_id).first()
            if not dep_task or dep_task.status != TaskStatus.COMPLETED:
                return False
        
        return True
    
    def get_workflow_tasks(self, workflow_id: str) -> List[Task]:
        """Get all tasks for a workflow"""
        return self.db.query(Task).filter(Task.workflow_id == workflow_id).all()
    
    def is_workflow_completed(self, workflow_id: str) -> bool:
        """Check if all tasks in workflow are completed or failed"""
        tasks = self.get_workflow_tasks(workflow_id)
        
        for task in tasks:
            if task.status in [TaskStatus.PENDING, TaskStatus.RUNNING]:
                return False
        
        return True
    
    def get_workflow_status(self, workflow_id: str) -> Dict[str, Any]:
        """Get overall workflow status"""
        tasks = self.get_workflow_tasks(workflow_id)
        
        status_counts = {
            TaskStatus.PENDING.value: 0,
            TaskStatus.RUNNING.value: 0,
            TaskStatus.COMPLETED.value: 0,
            TaskStatus.FAILED.value: 0
        }
        
        for task in tasks:
            status_counts[task.status.value] += 1
        
        return {
            "workflow_id": workflow_id,
            "total_tasks": len(tasks),
            "status_counts": status_counts,
            "is_completed": self.is_workflow_completed(workflow_id),
            "ready_tasks": len(self.get_ready_tasks(workflow_id))
        }
    
    def reset_failed_tasks(self, workflow_id: str) -> int:
        """Reset failed tasks to pending for retry"""
        failed_tasks = self.db.query(Task).filter(
            Task.workflow_id == workflow_id,
            Task.status == TaskStatus.FAILED
        ).all()
        
        count = 0
        for task in failed_tasks:
            self.transition_state(task.id, TaskStatus.PENDING)
            count += 1
        
        return count
