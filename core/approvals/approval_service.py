from typing import Optional
from sqlalchemy.orm import Session
from db.models import Approval, ApprovalStatus, Task
from pydantic import BaseModel

class ApprovalRequest(BaseModel):
    task_id: int
    workflow_id: Optional[str] = None
    action_name: Optional[str] = None
    required_role: Optional[str] = None
    reviewer: Optional[str] = None
    comments: Optional[str] = None

class ApprovalResponse(BaseModel):
    approved: bool
    approval_id: int
    status: ApprovalStatus
    message: Optional[str] = None

class ApprovalService:
    def __init__(self, db: Session):
        self.db = db
    
    def create_approval_request(self, request: ApprovalRequest) -> Approval:
        """Create a new approval request"""
        approval = Approval(
            workflow_id=request.workflow_id or "unknown",
            task_id=request.task_id,
            action_name=request.action_name or "unknown_action",
            required_role=request.required_role or "user",
            status=ApprovalStatus.PENDING,
            reviewer="system"
        )
        self.db.add(approval)
        self.db.commit()
        self.db.refresh(approval)
        return approval
    
    def check_approval(self, task_id: int) -> ApprovalResponse:
        """Check if a task has approval"""
        approval = self.db.query(Approval).filter(Approval.task_id == task_id).first()
        
        if not approval:
            # Create approval request if it doesn't exist
            approval = self.create_approval_request(ApprovalRequest(task_id=task_id))
        
        return ApprovalResponse(
            approved=approval.status == ApprovalStatus.APPROVED,
            approval_id=approval.id,
            status=approval.status,
            message=f"Approval status: {approval.status.value}"
        )
    
    def check_tool_approval(self, task_id: int, action_name: str, required_role: str) -> ApprovalResponse:
        """Check approval for a specific tool action"""
        approval = self.db.query(Approval).filter(
            Approval.task_id == task_id,
            Approval.action_name == action_name
        ).first()
        
        if not approval:
            # Create approval request for tool action
            approval = self.create_approval_request(ApprovalRequest(
                task_id=task_id,
                action_name=action_name,
                required_role=required_role
            ))
        
        # Auto-approve for demo purposes (in production, this would require actual approval)
        if approval.status == ApprovalStatus.PENDING:
            approval.status = ApprovalStatus.APPROVED
            approval.reviewer = "auto_approver"
            self.db.commit()
            self.db.refresh(approval)
        
        return ApprovalResponse(
            approved=approval.status == ApprovalStatus.APPROVED,
            approval_id=approval.id,
            status=approval.status,
            message=f"Tool '{action_name}' approval: {approval.status.value}"
        )
    
    def approve_task(self, request: ApprovalRequest) -> Approval:
        """Approve a task"""
        approval = self.db.query(Approval).filter(Approval.task_id == request.task_id).first()
        
        if not approval:
            approval = self.create_approval_request(request)
        
        approval.status = ApprovalStatus.APPROVED
        approval.reviewer = request.reviewer or "system"
        approval.comments = request.comments
        
        self.db.commit()
        self.db.refresh(approval)
        return approval
    
    def reject_task(self, request: ApprovalRequest) -> Approval:
        """Reject a task"""
        approval = self.db.query(Approval).filter(Approval.task_id == request.task_id).first()
        
        if not approval:
            approval = self.create_approval_request(request)
        
        approval.status = ApprovalStatus.REJECTED
        approval.reviewer = request.reviewer or "system"
        approval.comments = request.comments
        
        self.db.commit()
        self.db.refresh(approval)
        return approval
    
    def auto_approve_task(self, task_id: int, action_name: str = "task_execution", required_role: str = "system") -> Approval:
        """Auto-approve a task (for demo purposes)"""
        return self.approve_task(ApprovalRequest(
            task_id=task_id,
            action_name=action_name,
            required_role=required_role,
            reviewer="auto_approver"
        ))
    
    def is_action_approved(self, workflow_id: str, action: str) -> bool:
        """Check if an action is approved for a workflow"""
        approval = self.db.query(Approval).filter(
            Approval.workflow_id == workflow_id,
            Approval.action == action,  # Changed from action_name to action
            Approval.status == ApprovalStatus.APPROVED
        ).first()
        
        return approval is not None
    
    def create_approval_request(self, workflow_id: str, action: str, requested_by: str, task_id: Optional[int] = None) -> str:
        """Create a new approval request and return its ID"""
        approval = Approval(
            workflow_id=workflow_id,
            task_id=task_id,
            action=action,  # Changed from action_name to action
            status=ApprovalStatus.PENDING,
            requested_by=requested_by
            # Note: reviewer field not in model, removed
        )
        self.db.add(approval)
        self.db.commit()
        self.db.refresh(approval)
        return approval.id
    
    def approve_action(self, workflow_id: str, action: str, approved_by: str) -> bool:
        """Approve an action for a workflow"""
        approval = self.db.query(Approval).filter(
            Approval.workflow_id == workflow_id,
            Approval.action == action  # Changed from action_name to action
        ).first()
        
        if approval:
            approval.status = ApprovalStatus.APPROVED
            approval.reviewer = approved_by
            self.db.commit()
            return True
        return False
    
    def reject_action(self, workflow_id: str, action: str, approved_by: str, comments: str = "") -> bool:
        """Reject an action for a workflow"""
        approval = self.db.query(Approval).filter(
            Approval.workflow_id == workflow_id,
            Approval.action == action  # Changed from action_name to action
        ).first()
        
        if approval:
            approval.status = ApprovalStatus.REJECTED
            approval.reviewer = approved_by
            approval.comments = comments
            self.db.commit()
            return True
        return False
