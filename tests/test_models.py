import pytest
from datetime import datetime, timedelta
from db.models import Task, AgentLog, Approval, WorkflowMemory, TaskStatus, ApprovalStatus

class TestTaskModel:
    """Test Task model functionality"""
    
    def test_create_task(self, db_session, sample_task_data):
        """Test creating a task"""
        task = Task(**sample_task_data)
        db_session.add(task)
        db_session.commit()
        
        assert task.id is not None
        assert task.workflow_id == sample_task_data["workflow_id"]
        assert task.name == sample_task_data["name"]
        assert task.assigned_agent == sample_task_data["assigned_agent"]
        assert task.status == TaskStatus.PENDING
        assert task.dependencies == []
        assert task.step_order == 1
    
    def test_task_relationships(self, db_session, sample_task_data):
        """Test task relationships with logs and approvals"""
        # Create task
        task = Task(**sample_task_data)
        db_session.add(task)
        db_session.commit()
        
        # Create related log
        log = AgentLog(
            workflow_id=task.workflow_id,
            agent_name="Test Agent",
            action="test_action",
            status="SUCCESS",
            task_id=task.id,
            step_name="test_step"
        )
        db_session.add(log)
        
        # Create related approval
        approval = Approval(
            workflow_id=task.workflow_id,
            task_id=task.id,
            action_name="test_action",
            required_role="test_role",
            status=ApprovalStatus.APPROVED
        )
        db_session.add(approval)
        db_session.commit()
        
        # Test relationships
        assert len(task.logs) == 1
        assert len(task.approvals) == 1
        assert task.logs[0].agent_name == "Test Agent"
        assert task.approvals[0].status == ApprovalStatus.APPROVED

class TestAgentLogModel:
    """Test AgentLog model functionality"""
    
    def test_create_agent_log(self, db_session):
        """Test creating an agent log"""
        log = AgentLog(
            workflow_id="test-workflow",
            agent_name="Test Agent",
            action="test_action",
            status="SUCCESS",
            duration=1000,
            token_cost=50,
            metadata={"test": "data"},
            step_name="test_step"
        )
        db_session.add(log)
        db_session.commit()
        
        assert log.id is not None
        assert log.workflow_id == "test-workflow"
        assert log.agent_name == "Test Agent"
        assert log.action == "test_action"
        assert log.status == "SUCCESS"
        assert log.duration == 1000
        assert log.token_cost == 50
        assert log.step_name == "test_step"

class TestApprovalModel:
    """Test Approval model functionality"""
    
    def test_create_approval(self, db_session, sample_task_data):
        """Test creating an approval"""
        # First create a task
        task = Task(**sample_task_data)
        db_session.add(task)
        db_session.commit()
        
        # Create approval
        approval = Approval(
            workflow_id=task.workflow_id,
            task_id=task.id,
            action_name="test_action",
            required_role="test_role",
            status=ApprovalStatus.PENDING,
            reviewer="test_reviewer",
            comments="Test comment"
        )
        db_session.add(approval)
        db_session.commit()
        
        assert approval.id is not None
        assert approval.workflow_id == task.workflow_id
        assert approval.task_id == task.id
        assert approval.action_name == "test_action"
        assert approval.required_role == "test_role"
        assert approval.status == ApprovalStatus.PENDING
        assert approval.reviewer == "test_reviewer"
        assert approval.comments == "Test comment"

class TestWorkflowMemoryModel:
    """Test WorkflowMemory model functionality"""
    
    def test_create_workflow_memory(self, db_session, sample_memory_data):
        """Test creating workflow memory"""
        memory = WorkflowMemory(**sample_memory_data)
        db_session.add(memory)
        db_session.commit()
        
        assert memory.id is not None
        assert memory.workflow_id == sample_memory_data["workflow_id"]
        assert memory.agent_name == sample_memory_data["agent_name"]
        assert memory.step_name == sample_memory_data["step_name"]
        assert memory.memory_key == sample_memory_data["memory_key"]
        assert memory.memory_value == sample_memory_data["memory_value"]
        assert memory.expires_at is None
    
    def test_workflow_memory_with_expiration(self, db_session, sample_memory_data):
        """Test creating workflow memory with expiration"""
        expires_at = datetime.utcnow() + timedelta(hours=1)
        sample_memory_data["expires_at"] = expires_at
        
        memory = WorkflowMemory(**sample_memory_data)
        db_session.add(memory)
        db_session.commit()
        
        assert memory.expires_at == expires_at
    
    def test_workflow_memory_is_expired(self, db_session, sample_memory_data):
        """Test checking if memory is expired"""
        # Create expired memory
        expired_time = datetime.utcnow() - timedelta(hours=1)
        sample_memory_data["expires_at"] = expired_time
        
        memory = WorkflowMemory(**sample_memory_data)
        db_session.add(memory)
        db_session.commit()
        
        # Check if expired
        assert memory.expires_at < datetime.utcnow()
        
        # Create non-expired memory
        future_time = datetime.utcnow() + timedelta(hours=1)
        sample_memory_data["expires_at"] = future_time
        sample_memory_data["memory_key"] = "non_expired_key"
        
        non_expired_memory = WorkflowMemory(**sample_memory_data)
        db_session.add(non_expired_memory)
        db_session.commit()
        
        # Check if not expired
        assert non_expired_memory.expires_at > datetime.utcnow()
