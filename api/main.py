from fastapi import FastAPI, Depends, HTTPException, Security
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import asyncio

from db.database import get_db, create_tables
from agents.flows.dag_workflow import DAGWorkflow, WorkflowRequest, WorkflowResponse
from core.logging_service import LoggingService
from registry.templates.template_service import TemplateService
from registry.templates.template_models import WorkflowTemplateCreate, TemplateExecutionRequest
from observability.cost.cost_service import CostService
from core.rbac.rbac_service import RBACService
from core.rbac.user_context import UserContext, UserRole

# Create FastAPI app
app = FastAPI(
    title="VivanAI - Autonomous Agent Platform",
    description="Modular AI platform for SDLC workflows with DAG-based execution",
    version="2.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# RBAC Dependencies
def get_current_user(user_id: str = "default_user", db: Session = Depends(get_db)) -> UserContext:
    """Get current user context (mock implementation for now)"""
    try:
        rbac_service = RBACService(db)
        user_context = rbac_service.get_user_context(user_id)
        
        if not user_context:
            # Create default user and organization for demo
            org_id = rbac_service.create_organization("Demo Organization")
            user_id = rbac_service.create_user("Demo User", "demo@vivanai.com", org_id, "Admin")
            user_context = rbac_service.get_user_context(user_id)
        
        return user_context
    except Exception as e:
        # Fallback to default user context
        return UserContext(
            user_id="demo_user",
            user_name="Demo User",
            email="demo@vivanai.com",
            organization_id="demo_org",
            organization_name="Demo Organization",
            role=UserRole.ADMIN
        )

def require_permission(permission: str):
    """Decorator to require specific permission"""
    def permission_checker(current_user: UserContext = Depends(get_current_user)):
        if not current_user.has_permission(permission):
            raise HTTPException(
                status_code=403,
                detail=f"Permission denied. Required permission: {permission}"
            )
        return current_user
    return permission_checker

def require_role(required_role: UserRole):
    """Decorator to require specific role"""
    def role_checker(current_user: UserContext = Depends(get_current_user)):
        if current_user.role != required_role and current_user.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=403,
                detail=f"Access denied. Required role: {required_role.value}"
            )
        return current_user
    return role_checker

@app.on_event("startup")
async def startup_event():
    """Initialize database tables"""
    create_tables()

@app.post("/run-workflow", response_model=WorkflowResponse)
async def run_workflow(
    request: WorkflowRequest,
    current_user: UserContext = Depends(require_permission("run_workflow")),
    db: Session = Depends(get_db)
):
    """
    Execute DAG-based SDLC workflow: PO → Dev → QA → LabOps
    
    Input: requirement text
    Output: final result with execution logs and workflow_id
    """
    try:
        # ✅ CORRECT: API layer only calls workflow engine
        workflow = DAGWorkflow(db)
        result = await workflow.execute_workflow(request)
        
        # ✅ CORRECT: Return workflow engine response directly
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/workflow/{workflow_id}/status")
async def get_workflow_status(
    workflow_id: str,
    db: Session = Depends(get_db)
):
    """Get detailed workflow status"""
    try:
        workflow = DAGWorkflow(db)
        status = workflow.get_workflow_status(workflow_id)
        return status
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/workflow/{workflow_id}/logs")
async def get_workflow_logs(
    workflow_id: str,
    db: Session = Depends(get_db)
):
    """Get workflow execution logs"""
    try:
        workflow = DAGWorkflow(db)
        logs = workflow.get_workflow_logs(workflow_id)
        return {"workflow_id": workflow_id, "logs": logs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/logs")
async def get_execution_logs(db: Session = Depends(get_db)):
    """Get all execution logs through logging service"""
    try:
        logging_service = LoggingService(db)
        logs = logging_service.get_recent_logs(100)
        return {"logs": logs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/workflow/{workflow_id}/logs")
async def get_workflow_logs(
    workflow_id: str,
    db: Session = Depends(get_db)
):
    """Get workflow execution logs through logging service"""
    try:
        logging_service = LoggingService(db)
        logs = logging_service.get_recent_logs(100)
        return {"logs": logs}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/save-workflow-as-template", response_model=dict)
async def save_workflow_as_template(
    template_data: WorkflowTemplateCreate,
    db: Session = Depends(get_db)
):
    """Save an executed workflow as a reusable template"""
    try:
        template_service = TemplateService(db)
        template = template_service.save_workflow_as_template(
            workflow_id=template_data.workflow_id,
            template_data=template_data
        )
        
        return {
            "success": True,
            "template_id": template.id,
            "message": "Workflow saved as template successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/run-template", response_model=dict)
async def run_template(
    execution_request: TemplateExecutionRequest,
    db: Session = Depends(get_db)
):
    """Execute a workflow from a template"""
    try:
        template_service = TemplateService(db)
        result = await template_service.execute_template(execution_request)
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/templates", response_model=list)
async def get_templates(
    skip: int = 0,
    limit: int = 100,
    tags: str = None,
    current_user: UserContext = Depends(require_permission("view_data")),
    db: Session = Depends(get_db)
):
    """Get all available templates with organization filtering"""
    try:
        template_service = TemplateService(db)
        
        tag_list = None
        if tags:
            tag_list = [tag.strip() for tag in tags.split(",")]
        
        # Get templates filtered by organization
        templates = template_service.get_templates(
            skip=skip, 
            limit=limit, 
            tags=tag_list,
            organization_id=current_user.organization_id
        )
        return templates
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/templates/{template_id}", response_model=dict)
async def get_template(
    template_id: str,
    db: Session = Depends(get_db)
):
    """Get a specific template by ID"""
    try:
        template_service = TemplateService(db)
        template = template_service.get_template(template_id)
        
        if not template:
            raise HTTPException(status_code=404, detail="Template not found")
        
        return template.dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/templates/{template_id}/versions", response_model=list)
async def get_template_versions(
    template_id: str,
    db: Session = Depends(get_db)
):
    """Get all versions of a template"""
    try:
        template_service = TemplateService(db)
        versions = template_service.get_template_versions(template_id)
        return [version.dict() for version in versions]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/cost/{workflow_id}", response_model=dict)
async def get_workflow_cost(
    workflow_id: str,
    include_breakdown: bool = True,
    include_insights: bool = True,
    db: Session = Depends(get_db)
):
    """Get cost information for a specific workflow"""
    try:
        cost_service = CostService(db)
        cost_data = cost_service.get_workflow_cost(workflow_id, include_breakdown, include_insights)
        
        if not cost_data:
            raise HTTPException(status_code=404, detail="Cost data not found for workflow")
        
        return cost_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/cost/analytics", response_model=dict)
async def get_cost_analytics(
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get overall cost analytics"""
    try:
        cost_service = CostService(db)
        analytics = cost_service.get_cost_analytics(limit)
        return analytics
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "platform": "VivanAI", "version": "2.0.0"}

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "VivanAI - Autonomous Agent Platform for SDLC & LabOps",
        "version": "2.0.0",
        "features": [
            "DAG-based workflow execution",
            "Tool-based agent architecture",
            "Approval system with role validation",
            "Workflow memory management",
            "Comprehensive logging and observability",
            "Control plane validation",
            "Clean modular architecture",
            "LabOps infrastructure automation"
        ],
        "workflow": "PO → Dev → QA → LabOps",
        "endpoints": {
            "run_workflow": "/run-workflow",
            "workflow_status": "/workflow/{workflow_id}/status",
            "workflow_logs": "/workflow/{workflow_id}/logs",
            "logs": "/logs",
            "health": "/health"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
