import pytest
from unittest.mock import Mock
from core.rbac.rbac_service import RBACService
from core.rbac.user_context import UserContext, UserRole
from db.models import User, Organization
from sqlalchemy.orm import Session

class TestRBAC:
    """Test suite for Role-Based Access Control"""
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)
    
    @pytest.fixture
    def rbac_service(self, mock_db):
        """Create RBAC service instance"""
        return RBACService(mock_db)
    
    @pytest.fixture
    def sample_organization(self):
        """Sample organization for testing"""
        return Organization(
            id="org_12345678",
            name="Test Organization"
        )
    
    @pytest.fixture
    def admin_user(self, sample_organization):
        """Sample admin user"""
        return User(
            id="user_admin_001",
            name="Admin User",
            email="admin@test.com",
            organization_id=sample_organization.id,
            role="Admin"
        )
    
    @pytest.fixture
    def lead_user(self, sample_organization):
        """Sample lead user"""
        return User(
            id="user_lead_001",
            name="Lead User",
            email="lead@test.com",
            organization_id=sample_organization.id,
            role="Lead"
        )
    
    @pytest.fixture
    def viewer_user(self, sample_organization):
        """Sample viewer user"""
        return User(
            id="user_viewer_001",
            name="Viewer User",
            email="viewer@test.com",
            organization_id=sample_organization.id,
            role="Viewer"
        )
    
    def test_admin_full_access(self, rbac_service, admin_user, sample_organization):
        """Test that Admin has full access"""
        # Mock database queries
        rbac_service.db.query.return_value.filter.return_value.first.return_value = admin_user
        rbac_service.db.query.return_value.filter.return_value.first.return_value = sample_organization
        
        # Get user context
        user_context = rbac_service.get_user_context(admin_user.id)
        
        # Test Admin permissions
        assert user_context.has_permission("run_workflow") is True
        assert user_context.has_permission("approve_action") is True
        assert user_context.has_permission("create_template") is True
        assert user_context.has_permission("view_data") is True
        assert user_context.has_permission("delete_data") is True  # Admin should have all permissions
        
        # Test convenience methods
        assert user_context.can_run_workflow() is True
        assert user_context.can_approve_action() is True
        assert user_context.can_create_template() is True
        assert user_context.can_view_data() is True
    
    def test_lead_workflow_and_approval_access(self, rbac_service, lead_user, sample_organization):
        """Test that Lead can run workflows and approve actions"""
        # Mock database queries
        rbac_service.db.query.return_value.filter.return_value.first.return_value = lead_user
        rbac_service.db.query.return_value.filter.return_value.first.return_value = sample_organization
        
        # Get user context
        user_context = rbac_service.get_user_context(lead_user.id)
        
        # Test Lead permissions
        assert user_context.has_permission("run_workflow") is True
        assert user_context.has_permission("approve_action") is True
        assert user_context.has_permission("create_template") is True
        assert user_context.has_permission("view_data") is True
        assert user_context.has_permission("delete_data") is False  # Lead cannot delete
        
        # Test convenience methods
        assert user_context.can_run_workflow() is True
        assert user_context.can_approve_action() is True
        assert user_context.can_create_template() is True
        assert user_context.can_view_data() is True
    
    def test_viewer_read_only_access(self, rbac_service, viewer_user, sample_organization):
        """Test that Viewer has read-only access"""
        # Mock database queries
        rbac_service.db.query.return_value.filter.return_value.first.return_value = viewer_user
        rbac_service.db.query.return_value.filter.return_value.first.return_value = sample_organization
        
        # Get user context
        user_context = rbac_service.get_user_context(viewer_user.id)
        
        # Test Viewer permissions
        assert user_context.has_permission("run_workflow") is False
        assert user_context.has_permission("approve_action") is False
        assert user_context.has_permission("create_template") is False
        assert user_context.has_permission("view_data") is True
        assert user_context.has_permission("delete_data") is False
        
        # Test convenience methods
        assert user_context.can_run_workflow() is False
        assert user_context.can_approve_action() is False
        assert user_context.can_create_template() is False
        assert user_context.can_view_data() is True
    
    def test_organization_filter(self, rbac_service, admin_user):
        """Test organization filter generation"""
        # Mock database queries
        rbac_service.db.query.return_value.filter.return_value.first.return_value = admin_user
        
        # Get user context
        user_context = rbac_service.get_user_context(admin_user.id)
        
        # Test organization filter
        org_filter = user_context.get_organization_filter()
        
        expected_filter = {"organization_id": admin_user.organization_id}
        assert org_filter == expected_filter
    
    def test_create_organization(self, rbac_service):
        """Test creating a new organization"""
        # Mock database operations
        mock_org = Mock()
        mock_org.id = "org_new_12345678"
        mock_org.name = "New Organization"
        
        rbac_service.db.add.return_value = None
        rbac_service.db.commit.return_value = None
        rbac_service.db.refresh.return_value = None
        
        with patch('core.rbac.rbac_service.Organization') as mock_org_class:
            mock_org_class.return_value = mock_org
            
            # Create organization
            org_id = rbac_service.create_organization("New Organization")
            
            # Verify organization was created
            mock_org_class.assert_called_once_with(name="New Organization")
            rbac_service.db.add.assert_called_once()
            rbac_service.db.commit.assert_called_once()
            
            assert org_id == mock_org.id
    
    def test_create_user(self, rbac_service, sample_organization):
        """Test creating a new user"""
        # Mock database operations
        mock_user = Mock()
        mock_user.id = "user_new_12345678"
        
        # Mock organization query
        rbac_service.db.query.return_value.filter.return_value.first.return_value = sample_organization
        
        rbac_service.db.add.return_value = None
        rbac_service.db.commit.return_value = None
        rbac_service.db.refresh.return_value = None
        
        with patch('core.rbac.rbac_service.User') as mock_user_class:
            mock_user_class.return_value = mock_user
            
            # Create user
            user_id = rbac_service.create_user(
                name="New User",
                email="new@test.com",
                organization_id=sample_organization.id,
                role="Lead"
            )
            
            # Verify user was created
            mock_user_class.assert_called_once()
            assert mock_user_class.call_args[1]["name"] == "New User"
            assert mock_user_class.call_args[1]["email"] == "new@test.com"
            assert mock_user_class.call_args[1]["organization_id"] == sample_organization.id
            assert mock_user_class.call_args[1]["role"] == "Lead"
            
            rbac_service.db.add.assert_called_once()
            rbac_service.db.commit.assert_called_once()
            
            assert user_id == mock_user.id
    
    def test_create_user_invalid_role(self, rbac_service, sample_organization):
        """Test creating user with invalid role"""
        # Mock organization query
        rbac_service.db.query.return_value.filter.return_value.first.return_value = sample_organization
        
        # Try to create user with invalid role
        with pytest.raises(ValueError, match="Invalid role"):
            rbac_service.create_user(
                name="New User",
                email="new@test.com",
                organization_id=sample_organization.id,
                role="InvalidRole"
            )
    
    def test_create_user_nonexistent_org(self, rbac_service):
        """Test creating user with non-existent organization"""
        # Mock organization query to return None
        rbac_service.db.query.return_value.filter.return_value.first.return_value = None
        
        # Try to create user with non-existent organization
        with pytest.raises(ValueError, match="Organization .* not found"):
            rbac_service.create_user(
                name="New User",
                email="new@test.com",
                organization_id="nonexistent_org",
                role="Lead"
            )
    
    def test_update_user_role(self, rbac_service, admin_user):
        """Test updating user role"""
        # Mock database query
        mock_user = Mock()
        mock_user.role = "Lead"
        rbac_service.db.query.return_value.filter.return_value.first.return_value = mock_user
        rbac_service.db.commit.return_value = None
        
        # Update user role
        success = rbac_service.update_user_role(admin_user.id, "Viewer")
        
        # Verify role was updated
        assert success is True
        assert mock_user.role == "Viewer"
        rbac_service.db.commit.assert_called_once()
    
    def test_update_user_role_invalid(self, rbac_service, admin_user):
        """Test updating user role with invalid role"""
        # Mock database query
        mock_user = Mock()
        rbac_service.db.query.return_value.filter.return_value.first.return_value = mock_user
        
        # Try to update with invalid role
        with pytest.raises(ValueError, match="Invalid role"):
            rbac_service.update_user_role(admin_user.id, "InvalidRole")
    
    def test_get_organization_users(self, rbac_service, sample_organization, admin_user, lead_user, viewer_user):
        """Test getting all users in an organization"""
        # Mock database query
        mock_users = [admin_user, lead_user, viewer_user]
        rbac_service.db.query.return_value.filter.return_value.all.return_value = mock_users
        
        # Get organization users
        users = rbac_service.get_organization_users(sample_organization.id)
        
        # Verify results
        assert len(users) == 3
        assert all(user.organization_id == sample_organization.id for user in users)
        
        # Check roles
        roles = [user.role for user in users]
        assert "Admin" in roles
        assert "Lead" in roles
        assert "Viewer" in roles
    
    def test_get_user_organizations(self, rbac_service, admin_user):
        """Test getting organizations for a user"""
        # Mock database query
        rbac_service.db.query.return_value.filter.return_value.first.return_value = admin_user
        
        # Get user organizations
        orgs = rbac_service.get_user_organizations(admin_user.id)
        
        # Verify results
        assert len(orgs) == 1
        assert orgs[0] == admin_user.organization_id
    
    def test_get_user_nonexistent(self, rbac_service):
        """Test getting context for non-existent user"""
        # Mock database query to return None
        rbac_service.db.query.return_value.filter.return_value.first.return_value = None
        
        # Get user context
        user_context = rbac_service.get_user_context("nonexistent_user")
        
        # Should return None
        assert user_context is None
    
    def test_permission_validation(self, rbac_service, admin_user):
        """Test permission validation"""
        # Mock database queries
        rbac_service.db.query.return_value.filter.return_value.first.return_value = admin_user
        
        # Get user context
        user_context = rbac_service.get_user_context(admin_user.id)
        
        # Test permission validation
        assert rbac_service.validate_user_access(user_context, "run_workflow") is True
        assert rbac_service.validate_user_access(user_context, "view_data") is True
        
        # Test invalid permission
        assert rbac_service.validate_user_access(user_context, "invalid_permission") is False
