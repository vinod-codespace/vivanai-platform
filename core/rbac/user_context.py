from typing import Optional
from pydantic import BaseModel
from enum import Enum

class UserRole(str, Enum):
    ADMIN = "Admin"
    LEAD = "Lead"
    VIEWER = "Viewer"

class UserContext(BaseModel):
    """User context for multi-tenancy and RBAC"""
    user_id: str
    user_name: str
    email: str
    organization_id: str
    organization_name: str
    role: UserRole
    
    def has_permission(self, required_permission: str) -> bool:
        """Check if user has specific permission based on role"""
        if self.role == UserRole.ADMIN:
            return True  # Admin has all permissions
        
        if self.role == UserRole.LEAD:
            # Lead can run workflows and approve actions
            lead_permissions = ["run_workflow", "approve_action", "view_data", "create_template"]
            return required_permission in lead_permissions
        
        if self.role == UserRole.VIEWER:
            # Viewer can only view data
            viewer_permissions = ["view_data"]
            return required_permission in viewer_permissions
        
        return False
    
    def can_run_workflow(self) -> bool:
        """Check if user can run workflows"""
        return self.role in [UserRole.ADMIN, UserRole.LEAD]
    
    def can_approve_action(self) -> bool:
        """Check if user can approve actions"""
        return self.role in [UserRole.ADMIN, UserRole.LEAD]
    
    def can_create_template(self) -> bool:
        """Check if user can create templates"""
        return self.role in [UserRole.ADMIN, UserRole.LEAD]
    
    def can_view_data(self) -> bool:
        """Check if user can view data"""
        return True  # All roles can view data
    
    def get_organization_filter(self) -> dict:
        """Get organization filter for database queries"""
        return {"organization_id": self.organization_id}
