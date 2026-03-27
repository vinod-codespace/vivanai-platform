from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from datetime import datetime

from .workflow_models import (
    WorkflowDefinition, WorkflowVersion,
    WorkflowDefinitionCreate, WorkflowDefinitionUpdate, WorkflowVersionCreate,
    WorkflowDefinitionResponse, WorkflowVersionResponse, WorkflowExecutionRequest
)

class WorkflowService:
    """Service for managing workflow definitions"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_workflow(self, workflow_data: WorkflowDefinitionCreate) -> WorkflowDefinitionResponse:
        """Create a new workflow definition"""
        try:
            workflow = WorkflowDefinition(
                name=workflow_data.name,
                description=workflow_data.description,
                dag_definition=workflow_data.dag_definition,
                agent_sequence=workflow_data.agent_sequence,
                dependencies=workflow_data.dependencies,
                metadata=workflow_data.metadata,
                created_by=workflow_data.created_by
            )
            
            self.db.add(workflow)
            self.db.commit()
            self.db.refresh(workflow)
            
            # Create initial version
            self._create_workflow_version(
                workflow.id,
                "1.0.0",
                "Initial version",
                workflow_data.dag_definition,
                workflow_data.agent_sequence,
                workflow_data.dependencies,
                workflow_data.metadata,
                workflow_data.created_by
            )
            
            return self._workflow_to_response(workflow)
            
        except Exception as e:
            self.db.rollback()
            raise e
    
    def get_workflow(self, workflow_id: str) -> Optional[WorkflowDefinitionResponse]:
        """Get a workflow by ID"""
        workflow = self.db.query(WorkflowDefinition).filter(
            WorkflowDefinition.id == workflow_id,
            WorkflowDefinition.is_active == "true"
        ).first()
        
        if workflow:
            return self._workflow_to_response(workflow)
        return None
    
    def get_workflows(self, skip: int = 0, limit: int = 100) -> List[WorkflowDefinitionResponse]:
        """Get all active workflows"""
        workflows = self.db.query(WorkflowDefinition).filter(
            WorkflowDefinition.is_active == "true"
        ).offset(skip).limit(limit).all()
        
        return [self._workflow_to_response(workflow) for workflow in workflows]
    
    def update_workflow(self, workflow_id: str, update_data: WorkflowDefinitionUpdate) -> Optional[WorkflowDefinitionResponse]:
        """Update an existing workflow"""
        workflow = self.db.query(WorkflowDefinition).filter(WorkflowDefinition.id == workflow_id).first()
        
        if not workflow:
            return None
        
        try:
            # Update fields
            if update_data.name is not None:
                workflow.name = update_data.name
            if update_data.description is not None:
                workflow.description = update_data.description
            if update_data.dag_definition is not None:
                workflow.dag_definition = update_data.dag_definition
            if update_data.agent_sequence is not None:
                workflow.agent_sequence = update_data.agent_sequence
            if update_data.dependencies is not None:
                workflow.dependencies = update_data.dependencies
            if update_data.metadata is not None:
                workflow.metadata = update_data.metadata
            if update_data.is_active is not None:
                workflow.is_active = update_data.is_active
            
            workflow.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(workflow)
            
            return self._workflow_to_response(workflow)
            
        except Exception as e:
            self.db.rollback()
            raise e
    
    def delete_workflow(self, workflow_id: str) -> bool:
        """Soft delete a workflow"""
        workflow = self.db.query(WorkflowDefinition).filter(WorkflowDefinition.id == workflow_id).first()
        
        if workflow:
            workflow.is_active = "false"
            self.db.commit()
            return True
        return False
    
    def create_workflow_version(self, version_data: WorkflowVersionCreate) -> WorkflowVersionResponse:
        """Create a new version of a workflow"""
        try:
            # Verify workflow exists
            workflow = self.db.query(WorkflowDefinition).filter(
                WorkflowDefinition.id == version_data.workflow_id,
                WorkflowDefinition.is_active == "true"
            ).first()
            
            if not workflow:
                raise ValueError(f"Workflow {version_data.workflow_id} not found or inactive")
            
            # Check if version already exists
            existing_version = self.db.query(WorkflowVersion).filter(
                WorkflowVersion.workflow_id == version_data.workflow_id,
                WorkflowVersion.version == version_data.version
            ).first()
            
            if existing_version:
                raise ValueError(f"Version {version_data.version} already exists for this workflow")
            
            # Create version
            version = self._create_workflow_version(
                version_data.workflow_id,
                version_data.version,
                version_data.description,
                version_data.dag_definition,
                version_data.agent_sequence,
                version_data.dependencies,
                version_data.metadata,
                version_data.created_by,
                version_data.changelog
            )
            
            return self._version_to_response(version)
            
        except Exception as e:
            self.db.rollback()
            raise e
    
    def get_workflow_versions(self, workflow_id: str) -> List[WorkflowVersionResponse]:
        """Get all versions of a workflow"""
        versions = self.db.query(WorkflowVersion).filter(
            WorkflowVersion.workflow_id == workflow_id
        ).order_by(WorkflowVersion.created_at.desc()).all()
        
        return [self._version_to_response(version) for version in versions]
    
    def get_workflow_version(self, workflow_id: str, version: str) -> Optional[WorkflowVersionResponse]:
        """Get a specific version of a workflow"""
        version = self.db.query(WorkflowVersion).filter(
            WorkflowVersion.workflow_id == workflow_id,
            WorkflowVersion.version == version
        ).first()
        
        if version:
            return self._version_to_response(version)
        return None
    
    def _create_workflow_version(
        self,
        workflow_id: str,
        version: str,
        description: str,
        dag_definition: Dict[str, Any],
        agent_sequence: List[str],
        dependencies: Dict[str, List[str]],
        metadata: Dict[str, Any],
        created_by: str,
        changelog: Optional[str] = None
    ) -> WorkflowVersion:
        """Helper method to create a workflow version"""
        version = WorkflowVersion(
            workflow_id=workflow_id,
            version=version,
            description=description,
            dag_definition=dag_definition,
            agent_sequence=agent_sequence,
            dependencies=dependencies,
            metadata=metadata,
            changelog=changelog,
            created_by=created_by
        )
        
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)
        
        return version
    
    def _workflow_to_response(self, workflow: WorkflowDefinition) -> WorkflowDefinitionResponse:
        """Convert workflow model to response model"""
        templates_count = self.db.query(WorkflowDefinition).filter(
            WorkflowDefinition.id == workflow.id
        ).count()
        
        versions_count = self.db.query(WorkflowVersion).filter(
            WorkflowVersion.workflow_id == workflow.id
        ).count()
        
        return WorkflowDefinitionResponse(
            id=workflow.id,
            name=workflow.name,
            description=workflow.description,
            dag_definition=workflow.dag_definition,
            agent_sequence=workflow.agent_sequence or [],
            dependencies=workflow.dependencies or {},
            metadata=workflow.metadata or {},
            created_by=workflow.created_by,
            created_at=workflow.created_at,
            updated_at=workflow.updated_at,
            is_active=workflow.is_active,
            templates_count=templates_count,
            versions_count=versions_count
        )
    
    def _version_to_response(self, version: WorkflowVersion) -> WorkflowVersionResponse:
        """Convert version model to response model"""
        return WorkflowVersionResponse(
            id=version.id,
            workflow_id=version.workflow_id,
            version=version.version,
            description=version.description,
            dag_definition=version.dag_definition,
            agent_sequence=version.agent_sequence or [],
            dependencies=version.dependencies or {},
            metadata=version.metadata or {},
            changelog=version.changelog,
            created_by=version.created_by,
            created_at=version.created_at
        )
