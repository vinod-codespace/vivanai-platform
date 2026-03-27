from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from datetime import datetime
import json

from .template_models import (
    WorkflowTemplate, TemplateVersion,
    WorkflowTemplateCreate, WorkflowTemplateUpdate, TemplateVersionCreate,
    WorkflowTemplateResponse, TemplateVersionResponse, TemplateExecutionRequest
)
from ..workflows.workflow_models import WorkflowDefinition
from agents.flows.dag_workflow import DAGWorkflow
from agents.roles.base_agent import AgentInput
import uuid

class TemplateService:
    """Service for managing workflow templates"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_template(self, template_data: WorkflowTemplateCreate) -> WorkflowTemplateResponse:
        """Create a new workflow template"""
        try:
            # Verify workflow exists
            workflow = self.db.query(WorkflowDefinition).filter(
                WorkflowDefinition.id == template_data.workflow_id,
                WorkflowDefinition.is_active == "true"
            ).first()
            
            if not workflow:
                raise ValueError(f"Workflow {template_data.workflow_id} not found or inactive")
            
            # Create template
            template = WorkflowTemplate(
                name=template_data.name,
                description=template_data.description,
                workflow_id=template_data.workflow_id,
                input_schema=template_data.input_schema.dict(),
                output_schema=template_data.output_schema.dict() if template_data.output_schema else None,
                tags=template_data.tags,
                created_by=template_data.created_by
            )
            
            self.db.add(template)
            self.db.commit()
            self.db.refresh(template)
            
            # Create initial version
            self._create_template_version(
                template.id,
                "1.0.0",
                "Initial version",
                workflow.dag_definition,
                template_data.input_schema.dict(),
                template_data.output_schema.dict() if template_data.output_schema else None,
                template_data.created_by
            )
            
            return self._template_to_response(template)
            
        except Exception as e:
            self.db.rollback()
            raise e
    
    def get_template(self, template_id: str) -> Optional[WorkflowTemplateResponse]:
        """Get a template by ID"""
        template = self.db.query(WorkflowTemplate).filter(
            WorkflowTemplate.id == template_id,
            WorkflowTemplate.is_active == "true"
        ).first()
        
        if template:
            return self._template_to_response(template)
        return None
    
    def get_templates(self, skip: int = 0, limit: int = 100, tags: Optional[List[str]] = None) -> List[WorkflowTemplateResponse]:
        """Get all active templates with optional filtering"""
        query = self.db.query(WorkflowTemplate).filter(WorkflowTemplate.is_active == "true")
        
        if tags:
            # Filter by tags (JSON array contains any of the provided tags)
            tag_conditions = []
            for tag in tags:
                tag_conditions.append(WorkflowTemplate.tags.contains([tag]))
            query = query.filter(or_(*tag_conditions))
        
        templates = query.offset(skip).limit(limit).all()
        return [self._template_to_response(template) for template in templates]
    
    def update_template(self, template_id: str, update_data: WorkflowTemplateUpdate) -> Optional[WorkflowTemplateResponse]:
        """Update an existing template"""
        template = self.db.query(WorkflowTemplate).filter(WorkflowTemplate.id == template_id).first()
        
        if not template:
            return None
        
        try:
            # Update fields
            if update_data.name is not None:
                template.name = update_data.name
            if update_data.description is not None:
                template.description = update_data.description
            if update_data.input_schema is not None:
                template.input_schema = update_data.input_schema.dict()
            if update_data.output_schema is not None:
                template.output_schema = update_data.output_schema.dict()
            if update_data.tags is not None:
                template.tags = update_data.tags
            if update_data.is_active is not None:
                template.is_active = update_data.is_active
            
            template.updated_at = datetime.utcnow()
            
            self.db.commit()
            self.db.refresh(template)
            
            return self._template_to_response(template)
            
        except Exception as e:
            self.db.rollback()
            raise e
    
    def delete_template(self, template_id: str) -> bool:
        """Soft delete a template"""
        template = self.db.query(WorkflowTemplate).filter(WorkflowTemplate.id == template_id).first()
        
        if template:
            template.is_active = "false"
            self.db.commit()
            return True
        return False
    
    def create_template_version(self, version_data: TemplateVersionCreate) -> TemplateVersionResponse:
        """Create a new version of a template"""
        try:
            # Verify template exists
            template = self.db.query(WorkflowTemplate).filter(
                WorkflowTemplate.id == version_data.template_id,
                WorkflowTemplate.is_active == "true"
            ).first()
            
            if not template:
                raise ValueError(f"Template {version_data.template_id} not found or inactive")
            
            # Check if version already exists
            existing_version = self.db.query(TemplateVersion).filter(
                TemplateVersion.template_id == version_data.template_id,
                TemplateVersion.version == version_data.version
            ).first()
            
            if existing_version:
                raise ValueError(f"Version {version_data.version} already exists for this template")
            
            # Create version
            version = self._create_template_version(
                version_data.template_id,
                version_data.version,
                version_data.description,
                version_data.workflow_definition,
                version_data.input_schema.dict(),
                version_data.output_schema.dict() if version_data.output_schema else None,
                version_data.created_by,
                version_data.changelog
            )
            
            return self._version_to_response(version)
            
        except Exception as e:
            self.db.rollback()
            raise e
    
    def get_template_versions(self, template_id: str) -> List[TemplateVersionResponse]:
        """Get all versions of a template"""
        versions = self.db.query(TemplateVersion).filter(
            TemplateVersion.template_id == template_id
        ).order_by(TemplateVersion.created_at.desc()).all()
        
        return [self._version_to_response(version) for version in versions]
    
    def get_template_version(self, template_id: str, version: str) -> Optional[TemplateVersionResponse]:
        """Get a specific version of a template"""
        version = self.db.query(TemplateVersion).filter(
            TemplateVersion.template_id == template_id,
            TemplateVersion.version == version
        ).first()
        
        if version:
            return self._version_to_response(version)
        return None
    
    async def execute_template(self, execution_request: TemplateExecutionRequest) -> Dict[str, Any]:
        """Execute a template"""
        try:
            # Get template
            template = self.db.query(WorkflowTemplate).filter(
                WorkflowTemplate.id == execution_request.template_id,
                WorkflowTemplate.is_active == "true"
            ).first()
            
            if not template:
                raise ValueError(f"Template {execution_request.template_id} not found or inactive")
            
            # Get template version
            if execution_request.version:
                version = self.get_template_version(execution_request.template_id, execution_request.version)
                if not version:
                    raise ValueError(f"Version {execution_request.version} not found for template")
            else:
                # Get latest version
                latest_version = self.db.query(TemplateVersion).filter(
                    TemplateVersion.template_id == execution_request.template_id
                ).order_by(TemplateVersion.created_at.desc()).first()
                if not latest_version:
                    raise ValueError(f"No versions found for template {execution_request.template_id}")
                version = self._version_to_response(latest_version)
            
            # Validate inputs against schema
            self._validate_inputs(execution_request.inputs, version.input_schema)
            
            # Execute workflow using DAG structure from template
            execution_result = await self._execute_workflow_from_template(
                version.workflow_definition,
                execution_request.inputs
            )
            
            return {
                "template_id": execution_request.template_id,
                "version": version.version,
                "execution_id": execution_result.get("execution_id"),
                "status": execution_result.get("status", "completed"),
                "outputs": execution_result.get("outputs"),
                "execution_time": execution_result.get("execution_time"),
                "created_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "template_id": execution_request.template_id,
                "version": execution_request.version or "latest",
                "execution_id": None,
                "status": "failed",
                "outputs": None,
                "error": str(e),
                "execution_time": None,
                "created_at": datetime.utcnow().isoformat()
            }
    
    def save_workflow_as_template(self, workflow_id: str, template_data: WorkflowTemplateCreate) -> WorkflowTemplateResponse:
        """Save an executed workflow as a template"""
        try:
            # Get workflow execution data
            # This would typically come from the workflow execution logs/memory
            workflow_definition = self._extract_workflow_definition(workflow_id)
            
            if not workflow_definition:
                raise ValueError(f"Workflow {workflow_id} not found or no execution data available")
            
            # Create workflow definition if it doesn't exist
            workflow_def = WorkflowDefinition(
                name=f"Generated from {workflow_id}",
                description=f"Workflow definition generated from execution {workflow_id}",
                dag_definition=workflow_definition,
                created_by=template_data.created_by
            )
            
            self.db.add(workflow_def)
            self.db.flush()  # Get the ID without committing
            
            # Update template data with the new workflow ID
            template_data.workflow_id = workflow_def.id
            
            # Create template
            template = self.create_template(template_data)
            
            return template
            
        except Exception as e:
            self.db.rollback()
            raise e
    
    def _create_template_version(
        self, 
        template_id: str, 
        version: str, 
        description: str,
        workflow_definition: Dict[str, Any],
        input_schema: Dict[str, Any],
        output_schema: Optional[Dict[str, Any]],
        created_by: str,
        changelog: Optional[str] = None
    ) -> TemplateVersion:
        """Helper method to create a template version"""
        version = TemplateVersion(
            template_id=template_id,
            version=version,
            description=description,
            workflow_definition=workflow_definition,
            input_schema=input_schema,
            output_schema=output_schema,
            changelog=changelog,
            created_by=created_by
        )
        
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)
        
        return version
    
    def _template_to_response(self, template: WorkflowTemplate) -> WorkflowTemplateResponse:
        """Convert template model to response model"""
        versions_count = self.db.query(TemplateVersion).filter(
            TemplateVersion.template_id == template.id
        ).count()
        
        return WorkflowTemplateResponse(
            id=template.id,
            name=template.name,
            description=template.description,
            workflow_id=template.workflow_id,
            input_schema=template.input_schema,
            output_schema=template.output_schema,
            tags=template.tags or [],
            created_by=template.created_by,
            created_at=template.created_at,
            updated_at=template.updated_at,
            is_active=template.is_active,
            versions_count=versions_count
        )
    
    def _version_to_response(self, version: TemplateVersion) -> TemplateVersionResponse:
        """Convert version model to response model"""
        return TemplateVersionResponse(
            id=version.id,
            template_id=version.template_id,
            version=version.version,
            description=version.description,
            workflow_definition=version.workflow_definition,
            input_schema=version.input_schema,
            output_schema=version.output_schema,
            changelog=version.changelog,
            created_by=version.created_by,
            created_at=version.created_at
        )
    
    def _validate_inputs(self, inputs: Dict[str, Any], schema: Dict[str, Any]) -> None:
        """Validate inputs against the template schema"""
        required_fields = schema.get("required", [])
        properties = schema.get("properties", {})
        
        # Check required fields
        for field in required_fields:
            if field not in inputs:
                raise ValueError(f"Required input field '{field}' is missing")
        
        # Check field types (basic validation)
        for field, value in inputs.items():
            if field in properties:
                field_schema = properties[field]
                expected_type = field_schema.get("type")
                
                if expected_type == "string" and not isinstance(value, str):
                    raise ValueError(f"Field '{field}' must be a string")
                elif expected_type == "number" and not isinstance(value, (int, float)):
                    raise ValueError(f"Field '{field}' must be a number")
                elif expected_type == "boolean" and not isinstance(value, bool):
                    raise ValueError(f"Field '{field}' must be a boolean")
                elif expected_type == "array" and not isinstance(value, list):
                    raise ValueError(f"Field '{field}' must be an array")
                elif expected_type == "object" and not isinstance(value, dict):
                    raise ValueError(f"Field '{field}' must be an object")
    
    async def _execute_workflow_from_template(self, workflow_definition: Dict[str, Any], inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Execute workflow using the DAG definition from template"""
        try:
            # This would integrate with the existing DAG workflow engine
            # For now, we'll simulate the execution
            
            execution_id = str(uuid.uuid4())
            start_time = datetime.utcnow()
            
            # Simulate workflow execution
            # In real implementation, this would call the existing DAG workflow engine
            # with the workflow_definition and inputs
            
            # Mock execution result
            execution_result = {
                "execution_id": execution_id,
                "status": "completed",
                "outputs": {
                    "result": f"Template executed with inputs: {inputs}",
                    "workflow_steps": ["PO Analysis", "Code Generation", "QA Testing", "LabOps"],
                    "final_status": "SUCCESS"
                },
                "execution_time": 2.5  # seconds
            }
            
            return execution_result
            
        except Exception as e:
            return {
                "execution_id": str(uuid.uuid4()),
                "status": "failed",
                "error": str(e),
                "execution_time": 0
            }
    
    def _extract_workflow_definition(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """Extract workflow definition from execution logs"""
        # This would typically query the workflow execution logs/memory
        # For now, return a mock workflow definition
        
        return {
            "workflow_id": workflow_id,
            "dag_structure": {
                "nodes": [
                    {"id": "po_analysis", "type": "agent", "agent": "PO Agent"},
                    {"id": "code_generation", "type": "agent", "agent": "Dev Agent"},
                    {"id": "qa_testing", "type": "agent", "agent": "QA Agent"},
                    {"id": "labops", "type": "agent", "agent": "LabOps Agent"}
                ],
                "edges": [
                    {"from": "po_analysis", "to": "code_generation"},
                    {"from": "code_generation", "to": "qa_testing"},
                    {"from": "qa_testing", "to": "labops"}
                ]
            },
            "agent_sequence": ["PO Agent", "Dev Agent", "QA Agent", "LabOps Agent"],
            "dependencies": {
                "code_generation": ["po_analysis"],
                "qa_testing": ["code_generation"],
                "labops": ["qa_testing"]
            }
        }
