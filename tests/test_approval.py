import pytest
from unittest.mock import Mock, patch
from core.approvals.approval_service import ApprovalService
from db.models import Approval, ApprovalStatus
from sqlalchemy.orm import Session
from datetime import datetime

class TestApprovalSystem:
    """Test suite for approval system"""
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)
    
    @pytest.fixture
    def approval_service(self, mock_db):
        """Create approval service instance"""
        return ApprovalService(mock_db)
    
    @pytest.fixture
    def sample_approval_request(self):
        """Sample approval request"""
        return {
            "workflow_id": "test_workflow_001",
            "action": "code_generation",
            "requested_by": "dev_agent",
            "task_id": 1
        }
    
    def test_action_blocked_when_not_approved(self, approval_service, sample_approval_request):
        """Test that action is blocked when not approved"""
        # Mock database query to return no approved approval
        mock_query = Mock()
        mock_query.filter.return_value.filter.return_value.first.return_value = None
        approval_service.db.query.return_value = mock_query
        
        # Check if action is approved
        is_approved = approval_service.is_action_approved(
            workflow_id=sample_approval_request["workflow_id"],
            action=sample_approval_request["action"]
        )
        
        # Should return False (not approved)
        assert is_approved is False
    
    def test_action_allowed_when_approved(self, approval_service, sample_approval_request):
        """Test that action is allowed when approved"""
        # Create mock approval record
        mock_approval = Mock()
        mock_approval.status = ApprovalStatus.APPROVED
        mock_approval.approved_by = "admin_user"
        mock_approval.approved_at = datetime.utcnow()
        
        # Mock database query to return approved approval
        mock_query = Mock()
        mock_query.filter.return_value.filter.return_value.first.return_value = mock_approval
        approval_service.db.query.return_value = mock_query
        
        # Check if action is approved
        is_approved = approval_service.is_action_approved(
            workflow_id=sample_approval_request["workflow_id"],
            action=sample_approval_request["action"]
        )
        
        # Should return True (approved)
        assert is_approved is True
    
    def test_create_approval_request(self, approval_service, sample_approval_request):
        """Test creating an approval request"""
        # Mock database operations
        mock_approval = Mock()
        mock_approval.id = 1
        mock_approval.status = ApprovalStatus.PENDING
        
        approval_service.db.add.return_value = None
        approval_service.db.commit.return_value = None
        approval_service.db.refresh.return_value = None
        
        # Mock the Approval model constructor
        with patch('core.approvals.approval_service.Approval') as mock_approval_class:
            mock_approval_class.return_value = mock_approval
            
            # Create approval request
            approval_id = approval_service.create_approval_request(
                workflow_id=sample_approval_request["workflow_id"],
                action=sample_approval_request["action"],
                requested_by=sample_approval_request["requested_by"],
                task_id=sample_approval_request["task_id"]
            )
            
            # Verify approval was created
            mock_approval_class.assert_called_once()
            approval_service.db.add.assert_called_once()
            approval_service.db.commit.assert_called_once()
            
            assert approval_id == mock_approval.id
    
    def test_approve_action(self, approval_service, sample_approval_request):
        """Test approving an action"""
        # Create mock pending approval
        mock_approval = Mock()
        mock_approval.status = ApprovalStatus.PENDING
        mock_approval.approved_by = None
        mock_approval.approved_at = None
        
        # Mock database query to find pending approval
        mock_query = Mock()
        mock_query.filter.return_value.filter.return_value.first.return_value = mock_approval
        approval_service.db.query.return_value = mock_query
        
        # Approve the action
        success = approval_service.approve_action(
            workflow_id=sample_approval_request["workflow_id"],
            action=sample_approval_request["action"],
            approved_by="admin_user"
        )
        
        # Verify approval was updated
        assert success is True
        assert mock_approval.status == ApprovalStatus.APPROVED
        assert mock_approval.approved_by == "admin_user"
        assert mock_approval.approved_at is not None
        approval_service.db.commit.assert_called_once()
    
    def test_reject_action(self, approval_service, sample_approval_request):
        """Test rejecting an action"""
        # Create mock pending approval
        mock_approval = Mock()
        mock_approval.status = ApprovalStatus.PENDING
        
        # Mock database query to find pending approval
        mock_query = Mock()
        mock_query.filter.return_value.filter.return_value.first.return_value = mock_approval
        approval_service.db.query.return_value = mock_query
        
        # Reject the action
        success = approval_service.reject_action(
            workflow_id=sample_approval_request["workflow_id"],
            action=sample_approval_request["action"],
            approved_by="admin_user",
            comments="Rejected due to security concerns"
        )
        
        # Verify approval was updated
        assert success is True
        assert mock_approval.status == ApprovalStatus.REJECTED
        assert mock_approval.approved_by == "admin_user"
        assert mock_approval.comments == "Rejected due to security concerns"
        approval_service.db.commit.assert_called_once()
    
    def test_get_pending_approvals(self, approval_service):
        """Test getting pending approvals"""
        # Create mock pending approvals
        mock_approvals = [
            Mock(
                id=1,
                workflow_id="workflow_001",
                action="code_generation",
                requested_by="dev_agent",
                status=ApprovalStatus.PENDING
            ),
            Mock(
                id=2,
                workflow_id="workflow_002",
                action="infrastructure_provision",
                requested_by="labops_agent",
                status=ApprovalStatus.PENDING
            )
        ]
        
        # Mock database query
        mock_query = Mock()
        mock_query.filter.return_value.all.return_value = mock_approvals
        approval_service.db.query.return_value = mock_query
        
        # Get pending approvals
        pending_approvals = approval_service.get_pending_approvals()
        
        # Verify results
        assert len(pending_approvals) == 2
        assert all(approval.status == ApprovalStatus.PENDING for approval in pending_approvals)
    
    def test_approve_nonexistent_request(self, approval_service, sample_approval_request):
        """Test approving a non-existent approval request"""
        # Mock database query to return None (no approval found)
        mock_query = Mock()
        mock_query.filter.return_value.filter.return_value.first.return_value = None
        approval_service.db.query.return_value = mock_query
        
        # Try to approve non-existent request
        success = approval_service.approve_action(
            workflow_id="nonexistent_workflow",
            action="nonexistent_action",
            approved_by="admin_user"
        )
        
        # Should return False (approval not found)
        assert success is False
    
    def test_duplicate_approval_request(self, approval_service, sample_approval_request):
        """Test handling duplicate approval requests"""
        # Create mock existing approval
        mock_existing_approval = Mock()
        mock_existing_approval.status = ApprovalStatus.PENDING
        
        # Mock database query to return existing approval
        mock_query = Mock()
        mock_query.filter.return_value.first.return_value = mock_existing_approval
        approval_service.db.query.return_value = mock_query
        
        # Try to create duplicate approval request
        with patch('core.approvals.approval_service.Approval') as mock_approval_class:
            mock_approval_class.return_value = Mock()
            
            approval_id = approval_service.create_approval_request(
                workflow_id=sample_approval_request["workflow_id"],
                action=sample_approval_request["action"],
                requested_by=sample_approval_request["requested_by"]
            )
            
            # Should not create duplicate (existing approval found)
            mock_approval_class.assert_not_called()
            approval_service.db.add.assert_not_called()
    
    def test_approval_status_transitions(self, approval_service, sample_approval_request):
        """Test approval status transitions: PENDING → APPROVED/REJECTED"""
        # Create mock approval
        mock_approval = Mock()
        mock_approval.status = ApprovalStatus.PENDING
        
        # Mock database query
        mock_query = Mock()
        mock_query.filter.return_value.filter.return_value.first.return_value = mock_approval
        approval_service.db.query.return_value = mock_query
        
        # Test PENDING → APPROVED
        success = approval_service.approve_action(
            workflow_id=sample_approval_request["workflow_id"],
            action=sample_approval_request["action"],
            approved_by="admin_user"
        )
        
        assert success is True
        assert mock_approval.status == ApprovalStatus.APPROVED
        
        # Reset for rejection test
        mock_approval.status = ApprovalStatus.PENDING
        
        # Test PENDING → REJECTED
        success = approval_service.reject_action(
            workflow_id=sample_approval_request["workflow_id"],
            action=sample_approval_request["action"],
            approved_by="admin_user",
            comments="Rejected"
        )
        
        assert success is True
        assert mock_approval.status == ApprovalStatus.REJECTED
