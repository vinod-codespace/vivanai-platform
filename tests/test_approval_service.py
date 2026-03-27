import pytest
from core.approvals.approval_service import ApprovalService, ApprovalRequest
from db.models import Approval, ApprovalStatus, Task

class TestApprovalService:
    """Test ApprovalService functionality"""
    
    @pytest.fixture
    def approval_service(self, db_session):
        return ApprovalService(db_session)
    
    @pytest.fixture
    def sample_task(self, db_session, sample_task_data):
        """Create a sample task for testing"""
        task = Task(**sample_task_data)
        db_session.add(task)
        db_session.commit()
        return task
    
    def test_create_approval_request(self, approval_service, sample_task):
        """Test creating an approval request"""
        request = ApprovalRequest(
            task_id=sample_task.id,
            workflow_id=sample_task.workflow_id,
            action_name="test_action",
            required_role="test_role",
            reviewer="test_reviewer",
            comments="Test comment"
        )
        
        approval = approval_service.create_approval_request(request)
        
        assert approval.id is not None
        assert approval.task_id == sample_task.id
        assert approval.workflow_id == sample_task.workflow_id
        assert approval.action_name == "test_action"
        assert approval.required_role == "test_role"
        assert approval.status == ApprovalStatus.PENDING
        assert approval.reviewer == "test_reviewer"
        assert approval.comments == "Test comment"
    
    def test_check_approval_existing(self, approval_service, sample_task):
        """Test checking approval for existing request"""
        # Create approval request
        request = ApprovalRequest(
            task_id=sample_task.id,
            workflow_id=sample_task.workflow_id,
            action_name="test_action",
            required_role="test_role"
        )
        created_approval = approval_service.create_approval_request(request)
        
        # Check approval
        response = approval_service.check_approval(sample_task.id)
        
        assert response.approved is False  # Should be pending
        assert response.approval_id == created_approval.id
        assert response.status == ApprovalStatus.PENDING
        assert "Approval status: PENDING" in response.message
    
    def test_check_approval_non_existing(self, approval_service, sample_task):
        """Test checking approval for non-existing request"""
        response = approval_service.check_approval(sample_task.id)
        
        assert response.approved is False
        assert response.status == ApprovalStatus.PENDING
        assert "Approval status: PENDING" in response.message
        
        # Should have created a new approval request
        approvals = approval_service.db.query(Approval).filter(
            Approval.task_id == sample_task.id
        ).all()
        assert len(approvals) == 1
    
    def test_check_tool_approval(self, approval_service, sample_task):
        """Test checking tool approval"""
        response = approval_service.check_tool_approval(
            task_id=sample_task.id,
            action_name="code_generation",
            required_role="developer"
        )
        
        assert response.approved is True  # Should be auto-approved for demo
        assert response.status == ApprovalStatus.APPROVED
        assert "Tool 'code_generation' approval: APPROVED" in response.message
    
    def test_approve_task(self, approval_service, sample_task):
        """Test approving a task"""
        request = ApprovalRequest(
            task_id=sample_task.id,
            workflow_id=sample_task.workflow_id,
            action_name="test_action",
            required_role="test_role",
            reviewer="manager",
            comments="Approved for testing"
        )
        
        approval = approval_service.approve_task(request)
        
        assert approval.status == ApprovalStatus.APPROVED
        assert approval.reviewer == "manager"
        assert approval.comments == "Approved for testing"
    
    def test_reject_task(self, approval_service, sample_task):
        """Test rejecting a task"""
        request = ApprovalRequest(
            task_id=sample_task.id,
            workflow_id=sample_task.workflow_id,
            action_name="test_action",
            required_role="test_role",
            reviewer="manager",
            comments="Rejected for testing"
        )
        
        approval = approval_service.reject_task(request)
        
        assert approval.status == ApprovalStatus.REJECTED
        assert approval.reviewer == "manager"
        assert approval.comments == "Rejected for testing"
    
    def test_auto_approve_task(self, approval_service, sample_task):
        """Test auto-approving a task"""
        approval = approval_service.auto_approve_task(
            task_id=sample_task.id,
            action_name="test_action",
            required_role="system"
        )
        
        assert approval.status == ApprovalStatus.APPROVED
        assert approval.reviewer == "auto_approver"
        assert approval.action_name == "test_action"
        assert approval.required_role == "system"
    
    def test_approve_existing_approval(self, approval_service, sample_task):
        """Test approving an existing approval request"""
        # Create initial approval
        request = ApprovalRequest(
            task_id=sample_task.id,
            workflow_id=sample_task.workflow_id,
            action_name="test_action",
            required_role="test_role",
            reviewer="initial_reviewer"
        )
        initial_approval = approval_service.create_approval_request(request)
        
        # Approve the existing approval
        approve_request = ApprovalRequest(
            task_id=sample_task.id,
            reviewer="manager",
            comments="Now approved"
        )
        updated_approval = approval_service.approve_task(approve_request)
        
        # Should be the same approval
        assert initial_approval.id == updated_approval.id
        assert updated_approval.status == ApprovalStatus.APPROVED
        assert updated_approval.reviewer == "manager"
        assert updated_approval.comments == "Now approved"
    
    def test_check_approval_after_approval(self, approval_service, sample_task):
        """Test checking approval after it has been approved"""
        # Approve the task
        approval_service.auto_approve_task(sample_task.id)
        
        # Check approval
        response = approval_service.check_approval(sample_task.id)
        
        assert response.approved is True
        assert response.status == ApprovalStatus.APPROVED
        assert "Approval status: APPROVED" in response.message
    
    def test_multiple_tool_approvals(self, approval_service, sample_task):
        """Test multiple tool approvals for the same task"""
        # Check approval for different tools
        response1 = approval_service.check_tool_approval(
            task_id=sample_task.id,
            action_name="po_analysis",
            required_role="product_owner"
        )
        
        response2 = approval_service.check_tool_approval(
            task_id=sample_task.id,
            action_name="code_generation",
            required_role="developer"
        )
        
        response3 = approval_service.check_tool_approval(
            task_id=sample_task.id,
            action_name="qa_testing",
            required_role="qa_engineer"
        )
        
        # All should be approved
        assert response1.approved is True
        assert response2.approved is True
        assert response3.approved is True
        
        # Should have created separate approval records
        approvals = approval_service.db.query(Approval).filter(
            Approval.task_id == sample_task.id
        ).all()
        assert len(approvals) == 3
        
        # Check that each has different action_name
        action_names = [app.action_name for app in approvals]
        assert "po_analysis" in action_names
        assert "code_generation" in action_names
        assert "qa_testing" in action_names
    
    def test_approval_workflow_id_isolation(self, approval_service, sample_task_data):
        """Test that approvals are isolated by workflow_id"""
        # Create two tasks with different workflow_ids
        task1_data = sample_task_data.copy()
        task1_data["workflow_id"] = "workflow-1"
        task1 = Task(**task1_data)
        approval_service.db.add(task1)
        
        task2_data = sample_task_data.copy()
        task2_data["workflow_id"] = "workflow-2"
        task2 = Task(**task2_data)
        approval_service.db.add(task2)
        approval_service.db.commit()
        
        # Create approval for first task
        approval1 = approval_service.create_approval_request(ApprovalRequest(
            task_id=task1.id,
            workflow_id="workflow-1",
            action_name="test_action",
            required_role="test_role"
        ))
        
        # Create approval for second task
        approval2 = approval_service.create_approval_request(ApprovalRequest(
            task_id=task2.id,
            workflow_id="workflow-2",
            action_name="test_action",
            required_role="test_role"
        ))
        
        # Approve first task
        approval_service.approve_task(ApprovalRequest(
            task_id=task1.id,
            reviewer="manager",
            comments="Approved workflow 1"
        ))
        
        # Check that only first approval is approved
        response1 = approval_service.check_approval(task1.id)
        response2 = approval_service.check_approval(task2.id)
        
        assert response1.approved is True
        assert response2.approved is False
        
        # Verify workflow_id isolation
        assert approval1.workflow_id == "workflow-1"
        assert approval2.workflow_id == "workflow-2"
