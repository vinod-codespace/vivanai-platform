import pytest
from datetime import datetime, timedelta
from memory.memory_service import MemoryService
from db.models import WorkflowMemory

class TestMemoryService:
    """Test MemoryService functionality"""
    
    @pytest.fixture
    def memory_service(self, db_session):
        return MemoryService(db_session)
    
    def test_store_memory(self, memory_service, sample_memory_data):
        """Test storing memory"""
        memory = memory_service.store(**sample_memory_data)
        
        assert memory.id is not None
        assert memory.workflow_id == sample_memory_data["workflow_id"]
        assert memory.agent_name == sample_memory_data["agent_name"]
        assert memory.step_name == sample_memory_data["step_name"]
        assert memory.memory_key == sample_memory_data["memory_key"]
        assert memory.memory_value == sample_memory_data["memory_value"]
        assert memory.expires_at is None
    
    def test_store_memory_with_expiration(self, memory_service, sample_memory_data):
        """Test storing memory with expiration"""
        expires_in_hours = 2
        memory = memory_service.store(
            **sample_memory_data,
            expires_in_hours=expires_in_hours
        )
        
        assert memory.expires_at is not None
        expected_expiry = datetime.utcnow() + timedelta(hours=expires_in_hours)
        # Allow for small time difference (within 1 minute)
        time_diff = abs(memory.expires_at - expected_expiry)
        assert time_diff.total_seconds() < 60
    
    def test_retrieve_memory_exists(self, memory_service, sample_memory_data):
        """Test retrieving existing memory"""
        # Store memory
        stored_memory = memory_service.store(**sample_memory_data)
        
        # Retrieve memory
        retrieved_value = memory_service.retrieve(
            sample_memory_data["workflow_id"],
            sample_memory_data["memory_key"]
        )
        
        assert retrieved_value is not None
        assert retrieved_value == sample_memory_data["memory_value"]
    
    def test_retrieve_memory_not_exists(self, memory_service):
        """Test retrieving non-existing memory"""
        retrieved_value = memory_service.retrieve(
            "non-existent-workflow",
            "non-existent-key"
        )
        
        assert retrieved_value is None
    
    def test_retrieve_expired_memory(self, memory_service, sample_memory_data):
        """Test retrieving expired memory"""
        # Store memory with past expiration
        past_time = datetime.utcnow() - timedelta(hours=1)
        sample_memory_data["expires_at"] = past_time
        
        memory = memory_service.store(**sample_memory_data)
        
        # Try to retrieve expired memory
        retrieved_value = memory_service.retrieve(
            sample_memory_data["workflow_id"],
            sample_memory_data["memory_key"]
        )
        
        assert retrieved_value is None
        
        # Check that expired memory was deleted
        expired_memory = memory_service.db.query(WorkflowMemory).filter(
            WorkflowMemory.id == memory.id
        ).first()
        assert expired_memory is None
    
    def test_retrieve_by_agent(self, memory_service, sample_memory_data):
        """Test retrieving memory by agent"""
        workflow_id = sample_memory_data["workflow_id"]
        agent_name = sample_memory_data["agent_name"]
        
        # Store multiple memories for the same agent
        memory1 = memory_service.store(
            workflow_id=workflow_id,
            agent_name=agent_name,
            step_name="step1",
            memory_key="key1",
            memory_value={"data": "value1"}
        )
        
        memory2 = memory_service.store(
            workflow_id=workflow_id,
            agent_name=agent_name,
            step_name="step2",
            memory_key="key2",
            memory_value={"data": "value2"}
        )
        
        # Store memory for different agent
        memory3 = memory_service.store(
            workflow_id=workflow_id,
            agent_name="Different Agent",
            step_name="step3",
            memory_key="key3",
            memory_value={"data": "value3"}
        )
        
        # Retrieve memories for specific agent
        agent_memories = memory_service.retrieve_by_agent(workflow_id, agent_name)
        
        assert len(agent_memories) == 2
        memory_keys = [mem["memory_key"] for mem in agent_memories]
        assert "key1" in memory_keys
        assert "key2" in memory_keys
        assert "key3" not in memory_keys
    
    def test_retrieve_all(self, memory_service, sample_memory_data):
        """Test retrieving all memories for workflow"""
        workflow_id = sample_memory_data["workflow_id"]
        
        # Store multiple memories
        memory1 = memory_service.store(
            workflow_id=workflow_id,
            agent_name="Agent1",
            step_name="step1",
            memory_key="key1",
            memory_value={"data": "value1"}
        )
        
        memory2 = memory_service.store(
            workflow_id=workflow_id,
            agent_name="Agent2",
            step_name="step2",
            memory_key="key2",
            memory_value={"data": "value2"}
        )
        
        # Retrieve all memories
        all_memories = memory_service.retrieve_all(workflow_id)
        
        assert len(all_memories) == 2
        memory_keys = [mem["memory_key"] for mem in all_memories]
        assert "key1" in memory_keys
        assert "key2" in memory_keys
    
    def test_clear_expired(self, memory_service, sample_memory_data):
        """Test clearing expired memories"""
        workflow_id = sample_memory_data["workflow_id"]
        
        # Store non-expired memory
        memory1 = memory_service.store(
            workflow_id=workflow_id,
            agent_name="Agent1",
            step_name="step1",
            memory_key="key1",
            memory_value={"data": "value1"}
        )
        
        # Store expired memory
        past_time = datetime.utcnow() - timedelta(hours=1)
        memory2 = memory_service.store(
            workflow_id=workflow_id,
            agent_name="Agent2",
            step_name="step2",
            memory_key="key2",
            memory_value={"data": "value2"},
            expires_in_hours=-1  # Expired 1 hour ago
        )
        
        # Clear expired memories
        cleared_count = memory_service.clear_expired(workflow_id)
        
        assert cleared_count == 1
        
        # Check that expired memory was deleted
        remaining_memories = memory_service.retrieve_all(workflow_id)
        assert len(remaining_memories) == 1
        assert remaining_memories[0]["memory_key"] == "key1"
    
    def test_clear_workflow(self, memory_service, sample_memory_data):
        """Test clearing all memories for workflow"""
        workflow_id = sample_memory_data["workflow_id"]
        
        # Store multiple memories
        memory1 = memory_service.store(
            workflow_id=workflow_id,
            agent_name="Agent1",
            step_name="step1",
            memory_key="key1",
            memory_value={"data": "value1"}
        )
        
        memory2 = memory_service.store(
            workflow_id=workflow_id,
            agent_name="Agent2",
            step_name="step2",
            memory_key="key2",
            memory_value={"data": "value2"}
        )
        
        # Store memory for different workflow
        memory3 = memory_service.store(
            workflow_id="different-workflow",
            agent_name="Agent3",
            step_name="step3",
            memory_key="key3",
            memory_value={"data": "value3"}
        )
        
        # Clear workflow memories
        cleared_count = memory_service.clear_workflow(workflow_id)
        
        assert cleared_count == 2
        
        # Check that workflow memories were deleted
        workflow_memories = memory_service.retrieve_all(workflow_id)
        assert len(workflow_memories) == 0
        
        # Check that other workflow memories remain
        other_memories = memory_service.retrieve_all("different-workflow")
        assert len(other_memories) == 1
    
    def test_get_memory_summary(self, memory_service, sample_memory_data):
        """Test getting memory summary"""
        workflow_id = sample_memory_data["workflow_id"]
        
        # Store multiple memories
        memory1 = memory_service.store(
            workflow_id=workflow_id,
            agent_name="Agent1",
            step_name="step1",
            memory_key="key1",
            memory_value={"data": "value1"}
        )
        
        memory2 = memory_service.store(
            workflow_id=workflow_id,
            agent_name="Agent1",
            step_name="step2",
            memory_key="key2",
            memory_value={"data": "value2"}
        )
        
        memory3 = memory_service.store(
            workflow_id=workflow_id,
            agent_name="Agent2",
            step_name="step3",
            memory_key="key3",
            memory_value={"data": "value3"}
        )
        
        # Store expired memory
        memory4 = memory_service.store(
            workflow_id=workflow_id,
            agent_name="Agent3",
            step_name="step4",
            memory_key="key4",
            memory_value={"data": "value4"},
            expires_in_hours=-1  # Expired
        )
        
        # Get summary
        summary = memory_service.get_memory_summary(workflow_id)
        
        assert summary["workflow_id"] == workflow_id
        assert summary["total_entries"] == 4
        assert summary["active_entries"] == 3
        assert summary["expired_entries"] == 1
        assert summary["agent_counts"]["Agent1"] == 2
        assert summary["agent_counts"]["Agent2"] == 1
        assert summary["agent_counts"]["Agent3"] == 1
    
    def test_update_existing_memory(self, memory_service, sample_memory_data):
        """Test updating existing memory"""
        workflow_id = sample_memory_data["workflow_id"]
        memory_key = sample_memory_data["memory_key"]
        
        # Store initial memory
        memory1 = memory_service.store(**sample_memory_data)
        
        # Store memory with same key (should update)
        updated_data = {"updated": "value"}
        memory2 = memory_service.store(
            workflow_id=workflow_id,
            agent_name=sample_memory_data["agent_name"],
            step_name="updated_step",
            memory_key=memory_key,
            memory_value=updated_data
        )
        
        # Should be the same record
        assert memory1.id == memory2.id
        assert memory2.memory_value == updated_data
        assert memory2.step_name == "updated_step"
        
        # Retrieve should return updated value
        retrieved_value = memory_service.retrieve(workflow_id, memory_key)
        assert retrieved_value == updated_data
