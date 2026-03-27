from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from db.models import WorkflowMemory

class MemoryService:
    """Service for managing workflow memory"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def store(
        self,
        workflow_id: str,
        agent_name: str,
        step_name: str,
        memory_key: str,
        memory_value: Dict[str, Any],
        expires_in_hours: Optional[int] = None
    ) -> WorkflowMemory:
        """Store data in workflow memory"""
        
        expires_at = None
        if expires_in_hours:
            expires_at = datetime.utcnow() + timedelta(hours=expires_in_hours)
        
        # Check if memory key already exists and update
        existing = self.db.query(WorkflowMemory).filter(
            WorkflowMemory.workflow_id == workflow_id,
            WorkflowMemory.memory_key == memory_key
        ).first()
        
        if existing:
            existing.memory_value = memory_value
            existing.expires_at = expires_at
            self.db.commit()
            self.db.refresh(existing)
            return existing
        
        # Create new memory entry
        memory = WorkflowMemory(
            workflow_id=workflow_id,
            agent_name=agent_name,
            step_name=step_name,
            memory_key=memory_key,
            memory_value=memory_value,
            expires_at=expires_at
        )
        
        self.db.add(memory)
        self.db.commit()
        self.db.refresh(memory)
        return memory
    
    def retrieve(self, workflow_id: str, memory_key: str) -> Optional[Dict[str, Any]]:
        """Retrieve data from workflow memory"""
        memory = self.db.query(WorkflowMemory).filter(
            WorkflowMemory.workflow_id == workflow_id,
            WorkflowMemory.memory_key == memory_key
        ).first()
        
        if not memory:
            return None
        
        # Check if expired
        if memory.expires_at and memory.expires_at < datetime.utcnow():
            self.db.delete(memory)
            self.db.commit()
            return None
        
        return memory.memory_value
    
    def retrieve_by_agent(self, workflow_id: str, agent_name: str) -> List[Dict[str, Any]]:
        """Retrieve all memory entries for a specific agent"""
        memories = self.db.query(WorkflowMemory).filter(
            WorkflowMemory.workflow_id == workflow_id,
            WorkflowMemory.agent_name == agent_name
        ).all()
        
        results = []
        for memory in memories:
            # Skip expired entries
            if memory.expires_at and memory.expires_at < datetime.utcnow():
                self.db.delete(memory)
                continue
            
            results.append({
                "memory_key": memory.memory_key,
                "memory_value": memory.memory_value,
                "step_name": memory.step_name,
                "created_at": memory.created_at
            })
        
        self.db.commit()
        return results
    
    def retrieve_all(self, workflow_id: str) -> List[Dict[str, Any]]:
        """Retrieve all memory entries for a workflow"""
        memories = self.db.query(WorkflowMemory).filter(
            WorkflowMemory.workflow_id == workflow_id
        ).all()
        
        results = []
        for memory in memories:
            # Skip expired entries
            if memory.expires_at and memory.expires_at < datetime.utcnow():
                self.db.delete(memory)
                continue
            
            results.append({
                "memory_key": memory.memory_key,
                "memory_value": memory.memory_value,
                "agent_name": memory.agent_name,
                "step_name": memory.step_name,
                "created_at": memory.created_at
            })
        
        self.db.commit()
        return results
    
    def clear_expired(self, workflow_id: str = None) -> int:
        """Clear expired memory entries"""
        query = self.db.query(WorkflowMemory).filter(
            WorkflowMemory.expires_at < datetime.utcnow()
        )
        
        if workflow_id:
            query = query.filter(WorkflowMemory.workflow_id == workflow_id)
        
        expired = query.all()
        count = len(expired)
        
        for memory in expired:
            self.db.delete(memory)
        
        self.db.commit()
        return count
    
    def clear_workflow(self, workflow_id: str) -> int:
        """Clear all memory entries for a workflow"""
        memories = self.db.query(WorkflowMemory).filter(
            WorkflowMemory.workflow_id == workflow_id
        ).all()
        
        count = len(memories)
        for memory in memories:
            self.db.delete(memory)
        
        self.db.commit()
        return count
    
    def get_memory_summary(self, workflow_id: str) -> Dict[str, Any]:
        """Get summary of memory usage for a workflow"""
        memories = self.db.query(WorkflowMemory).filter(
            WorkflowMemory.workflow_id == workflow_id
        ).all()
        
        agent_counts = {}
        total_entries = 0
        expired_count = 0
        
        for memory in memories:
            total_entries += 1
            
            # Check if expired
            if memory.expires_at and memory.expires_at < datetime.utcnow():
                expired_count += 1
                continue
            
            agent_counts[memory.agent_name] = agent_counts.get(memory.agent_name, 0) + 1
        
        return {
            "workflow_id": workflow_id,
            "total_entries": total_entries,
            "active_entries": total_entries - expired_count,
            "expired_entries": expired_count,
            "agent_counts": agent_counts
        }
