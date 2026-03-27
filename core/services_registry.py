from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

class ServicesRegistry:
    """Centralized services registry for dependency injection"""
    
    def __init__(self):
        self._services: Dict[str, Any] = {}
        self._db_session: Optional[Session] = None
    
    def set_db_session(self, db: Session):
        """Set database session for the registry"""
        self._db_session = db
    
    def register_service(self, name: str, service: Any):
        """Register a service in the registry"""
        self._services[name] = service
    
    def get_service(self, name: str) -> Any:
        """Get a service from the registry"""
        if name not in self._services:
            raise ValueError(f"Service '{name}' not found in registry")
        return self._services[name]
    
    def get_logging_service(self):
        """Get logging service"""
        from core.logging_service import LoggingService
        if "logging" not in self._services:
            if not self._db_session:
                raise ValueError("Database session not set")
            self._services["logging"] = LoggingService(self._db_session)
        return self._services["logging"]
    
    def get_memory_service(self):
        """Get memory service"""
        from memory.memory_service import MemoryService
        if "memory" not in self._services:
            if not self._db_session:
                raise ValueError("Database session not set")
            self._services["memory"] = MemoryService(self._db_session)
        return self._services["memory"]
    
    def get_approval_service(self):
        """Get approval service"""
        from core.approvals.approval_service import ApprovalService
        if "approval" not in self._services:
            if not self._db_session:
                raise ValueError("Database session not set")
            self._services["approval"] = ApprovalService(self._db_session)
        return self._services["approval"]
    
    def get_control_plane(self):
        """Get control plane service"""
        from core.control_plane import ControlPlane
        if "control_plane" not in self._services:
            if not self._db_session:
                raise ValueError("Database session not set")
            self._services["control_plane"] = ControlPlane(self._db_session)
        return self._services["control_plane"]
    
    def create_tool_registry(self):
        """Create tool registry without global state"""
        from tools.base_tool import ToolRegistry
        tool_registry = ToolRegistry()
        
        # Register SDLC tools
        from tools.agent_tools import POAnalysisTool, CodeGenerationTool, QATestingTool
        tool_registry.register_tool(POAnalysisTool())
        tool_registry.register_tool(CodeGenerationTool())
        tool_registry.register_tool(QATestingTool())
        
        # Register LabOps tools
        from tools.labops.provision_environment_tool import ProvisionEnvironmentTool
        from tools.labops.check_environment_status_tool import CheckEnvironmentStatusTool
        from tools.labops.incident_handler_tool import IncidentHandlerTool
        tool_registry.register_tool(ProvisionEnvironmentTool())
        tool_registry.register_tool(CheckEnvironmentStatusTool())
        tool_registry.register_tool(IncidentHandlerTool())
        
        return tool_registry

# Global registry instance (will be properly initialized per workflow)
services_registry = ServicesRegistry()
