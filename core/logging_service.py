from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime
from db.models import AgentLog

class LoggingService:
    """Abstracted logging service for agents and tools"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_agent_log(
        self,
        workflow_id: str,
        agent_name: str,
        action: str,
        status: str,
        task_id: Optional[int] = None,
        step_name: Optional[str] = None,
        duration: Optional[int] = None,
        token_cost: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AgentLog:
        """Create an agent log entry"""
        log_entry = AgentLog(
            workflow_id=workflow_id,
            agent_name=agent_name,
            action=action,
            status=status,
            timestamp=datetime.utcnow(),
            duration=duration,
            token_cost=token_cost or 0,
            metadata=metadata or {},
            task_id=task_id,
            step_name=step_name
        )
        
        self.db.add(log_entry)
        self.db.commit()
        self.db.refresh(log_entry)
        return log_entry
    
    def update_log_status(
        self,
        log_entry: AgentLog,
        status: str,
        duration: Optional[int] = None,
        metadata_updates: Optional[Dict[str, Any]] = None
    ):
        """Update an existing log entry"""
        log_entry.status = status
        if duration is not None:
            log_entry.duration = duration
        if metadata_updates:
            log_entry.metadata.update(metadata_updates)
        
        self.db.commit()
    
    def get_workflow_logs(self, workflow_id: str) -> list:
        """Get all logs for a workflow"""
        logs = self.db.query(AgentLog).filter(
            AgentLog.workflow_id == workflow_id
        ).order_by(AgentLog.timestamp).all()
        
        return [
            {
                "id": log.id,
                "workflow_id": log.workflow_id,
                "agent_name": log.agent_name,
                "action": log.action,
                "status": log.status,
                "timestamp": log.timestamp,
                "duration": log.duration,
                "token_cost": log.token_cost,
                "metadata": log.metadata,
                "task_id": log.task_id,
                "step_name": log.step_name
            }
            for log in logs
        ]
    
    def get_recent_logs(self, limit: int = 100) -> list:
        """Get recent logs across all workflows"""
        logs = self.db.query(AgentLog).order_by(
            AgentLog.timestamp.desc()
        ).limit(limit).all()
        
        return [
            {
                "id": log.id,
                "workflow_id": log.workflow_id,
                "agent_name": log.agent_name,
                "action": log.action,
                "status": log.status,
                "timestamp": log.timestamp,
                "duration": log.duration,
                "token_cost": log.token_cost,
                "metadata": log.metadata,
                "task_id": log.task_id,
                "step_name": log.step_name
            }
            for log in logs
        ]
