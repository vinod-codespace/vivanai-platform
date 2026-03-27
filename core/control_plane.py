from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from db.models import Task, TaskStatus
from core.approvals.approval_service import ApprovalService

class ControlPlane:
    """Control plane for validating actions before execution"""
    
    def __init__(self, db: Session):
        self.db = db
        self.approval_service = ApprovalService(db)
    
    def validate_agent_execution(
        self,
        task: Task,
        agent_name: str,
        workflow_id: str
    ) -> Dict[str, Any]:
        """Validate agent execution before proceeding"""
        
        validation_result = {
            "approved": True,
            "reason": "Validation passed",
            "requirements_met": []
        }
        
        # 1. Check task state
        if task.status != TaskStatus.RUNNING:
            validation_result["approved"] = False
            validation_result["reason"] = f"Task {task.id} is not in RUNNING state"
            return validation_result
        
        validation_result["requirements_met"].append("Task in RUNNING state")
        
        # 2. Check workflow consistency
        if task.workflow_id != workflow_id:
            validation_result["approved"] = False
            validation_result["reason"] = "Workflow ID mismatch"
            return validation_result
        
        validation_result["requirements_met"].append("Workflow ID consistent")
        
        # 3. Check agent assignment
        if task.assigned_agent != agent_name:
            validation_result["approved"] = False
            validation_result["reason"] = f"Task assigned to {task.assigned_agent}, not {agent_name}"
            return validation_result
        
        validation_result["requirements_met"].append("Agent assignment correct")
        
        # 4. Check dependencies (for Dev Agent specifically)
        if agent_name == "Dev Agent" and task.dependencies:
            # Verify PO task is completed
            for dep_id in task.dependencies:
                dep_task = self.db.query(Task).filter(Task.id == dep_id).first()
                if not dep_task or dep_task.status != TaskStatus.COMPLETED:
                    validation_result["approved"] = False
                    validation_result["reason"] = f"Dependency task {dep_id} not completed"
                    return validation_result
            
            validation_result["requirements_met"].append("All dependencies completed")
        
        # 5. Check dependencies (for LabOps Agent specifically)
        if agent_name == "LabOps Agent" and task.dependencies:
            # Verify QA task is completed
            for dep_id in task.dependencies:
                dep_task = self.db.query(Task).filter(Task.id == dep_id).first()
                if not dep_task or dep_task.status != TaskStatus.COMPLETED:
                    validation_result["approved"] = False
                    validation_result["reason"] = f"Dependency task {dep_id} not completed"
                    return validation_result
            
            validation_result["requirements_met"].append("All dependencies completed")
        
        return validation_result
    
    def validate_tool_execution(
        self,
        tool_name: str,
        required_role: str,
        task_id: Optional[int],
        workflow_id: str
    ) -> Dict[str, Any]:
        """Validate tool execution before proceeding"""
        
        validation_result = {
            "approved": True,
            "reason": "Tool validation passed",
            "requirements_met": []
        }
        
        # 1. Check tool approval
        if task_id:
            approval_result = self.approval_service.check_tool_approval(
                task_id=task_id,
                action_name=tool_name,
                required_role=required_role
            )
            
            if not approval_result.approved:
                validation_result["approved"] = False
                validation_result["reason"] = f"Tool not approved: {approval_result.status.value}"
                return validation_result
            
            validation_result["requirements_met"].append("Tool approval granted")
        
        # 2. Check role requirements (basic validation)
        valid_roles = ["product_owner", "developer", "qa_engineer", "labops_engineer", "system", "user"]
        if required_role not in valid_roles:
            validation_result["approved"] = False
            validation_result["reason"] = f"Invalid required role: {required_role}"
            return validation_result
        
        validation_result["requirements_met"].append("Role requirement valid")
        
        return validation_result
    
    def pre_execution_check(
        self,
        task: Task,
        agent_name: str,
        workflow_id: str,
        tools_to_execute: Optional[list] = None
    ) -> Dict[str, Any]:
        """Comprehensive pre-execution validation"""
        
        check_result = {
            "approved": True,
            "reason": "All checks passed",
            "agent_validation": None,
            "tool_validations": [],
            "blocking_issues": []
        }
        
        # Validate agent execution
        agent_validation = self.validate_agent_execution(task, agent_name, workflow_id)
        check_result["agent_validation"] = agent_validation
        
        if not agent_validation["approved"]:
            check_result["approved"] = False
            check_result["reason"] = agent_validation["reason"]
            check_result["blocking_issues"].append(agent_validation["reason"])
            return check_result
        
        # Validate tools if specified
        if tools_to_execute:
            for tool_name, required_role in tools_to_execute:
                tool_validation = self.validate_tool_execution(
                    tool_name=tool_name,
                    required_role=required_role,
                    task_id=task.id,
                    workflow_id=workflow_id
                )
                check_result["tool_validations"].append(tool_validation)
                
                if not tool_validation["approved"]:
                    check_result["approved"] = False
                    check_result["blocking_issues"].append(tool_validation["reason"])
        
        return check_result
