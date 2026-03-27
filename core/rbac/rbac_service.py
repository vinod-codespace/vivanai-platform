from typing import Optional, List
from sqlalchemy.orm import Session
from .user_context import UserContext, UserRole
from db.models import User, Organization

class RBACService:
    """Service for Role-Based Access Control and multi-tenancy"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_user_context(self, user_id: str) -> Optional[UserContext]:
        """Get user context with organization and role information"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                return None
            
            organization = self.db.query(Organization).filter(
                Organization.id == user.organization_id
            ).first()
            
            if not organization:
                return None
            
            return UserContext(
                user_id=user.id,
                user_name=user.name,
                email=user.email,
                organization_id=user.organization_id,
                organization_name=organization.name,
                role=UserRole(user.role)
            )
            
        except Exception as e:
            raise e
    
    def validate_user_access(self, user_context: UserContext, required_permission: str) -> bool:
        """Validate if user has required permission"""
        return user_context.has_permission(required_permission)
    
    def get_organization_users(self, organization_id: str) -> List[UserContext]:
        """Get all users in an organization"""
        try:
            users = self.db.query(User).filter(
                User.organization_id == organization_id
            ).all()
            
            user_contexts = []
            for user in users:
                user_contexts.append(UserContext(
                    user_id=user.id,
                    user_name=user.name,
                    email=user.email,
                    organization_id=user.organization_id,
                    organization_name="",  # Will be filled if needed
                    role=UserRole(user.role)
                ))
            
            return user_contexts
            
        except Exception as e:
            raise e
    
    def create_organization(self, name: str) -> str:
        """Create a new organization"""
        try:
            org = Organization(name=name)
            self.db.add(org)
            self.db.commit()
            self.db.refresh(org)
            return org.id
            
        except Exception as e:
            self.db.rollback()
            raise e
    
    def create_user(self, name: str, email: str, organization_id: str, role: str = "Viewer") -> str:
        """Create a new user in an organization"""
        try:
            # Validate organization exists
            org = self.db.query(Organization).filter(
                Organization.id == organization_id
            ).first()
            
            if not org:
                raise ValueError(f"Organization {organization_id} not found")
            
            # Validate role
            if role not in [r.value for r in UserRole]:
                raise ValueError(f"Invalid role: {role}")
            
            user = User(
                name=name,
                email=email,
                organization_id=organization_id,
                role=role
            )
            
            self.db.add(user)
            self.db.commit()
            self.db.refresh(user)
            return user.id
            
        except Exception as e:
            self.db.rollback()
            raise e
    
    def update_user_role(self, user_id: str, new_role: str) -> bool:
        """Update user role"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                return False
            
            if new_role not in [r.value for r in UserRole]:
                raise ValueError(f"Invalid role: {new_role}")
            
            user.role = new_role
            self.db.commit()
            return True
            
        except Exception as e:
            self.db.rollback()
            raise e
    
    def get_user_organizations(self, user_id: str) -> List[str]:
        """Get all organizations for a user"""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                return []
            
            return [user.organization_id]
            
        except Exception as e:
            raise e
