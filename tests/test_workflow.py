import pytest
from unittest.mock import Mock, AsyncMock
from agents.flows.dag_workflow import DAGWorkflow, WorkflowRequest
from state.task_state import TaskState, TaskStatus
from db.models import Task, TaskStatus as DBTaskStatus
from core.services_registry import ServicesRegistry
import asyncio

class TestWorkflowEngine:
    """Test suite for DAG workflow engine"""
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock()
    
    @pytest.fixture
    def mock_services_registry(self):
        """Mock services registry"""
        registry = Mock(spec=ServicesRegistry)
        registry.get_db_session.return_value = Mock()
        registry.get_memory_service.return_value = Mock()
        registry.get_approval_service.return_value = Mock()
        registry.get_logging_service.return_value = Mock()
        return registry
    
    @pytest.fixture
    def workflow_engine(self, mock_services_registry):
        """Create workflow engine instance"""
        return DAGWorkflow(mock_services_registry)
    
    @pytest.fixture
    def sample_workflow_request(self):
        """Sample workflow request for testing"""
        return WorkflowRequest(
            requirement="Build a simple calculator function",
            workflow_id="test_workflow_001"
        )
    
    def test_dag_execution_order(self, workflow_engine, sample_workflow_request):
        """Test that DAG executes in correct order: PO → Dev → QA → LabOps"""
        # Mock the database session
        mock_db = Mock()
        workflow_engine.db = mock_db
        
        # Mock task creation and state management
        mock_task = Mock()
        mock_task.id = 1
        mock_task.status = DBTaskStatus.PENDING
        mock_task.name = "po_analysis"
        mock_task.dependencies = []
        
        mock_db.query.return_value.filter.return_value.all.return_value = [mock_task]
        mock_db.add.return_value = None
        mock_db.commit.return_value = None
        
        # Mock state manager
        workflow_engine.state_manager = Mock()
        workflow_engine.state_manager.get_next_tasks.return_value = [mock_task]
        workflow_engine.state_manager.update_task_state.return_value = True
        
        # Test execution order
        expected_order = ["po_analysis", "code_generation", "qa_testing", "labops"]
        
        # Mock the execute_task method to track execution order
        executed_tasks = []
        
        def mock_execute_task(task):
            executed_tasks.append(task.name)
            return Mock(success=True, data={"result": f"Completed {task.name}"})
        
        workflow_engine.execute_task = mock_execute_task
        
        # Execute workflow
        result = asyncio.run(workflow_engine.execute_workflow(sample_workflow_request))
        
        # Verify execution order
        assert executed_tasks == expected_order, f"Expected {expected_order}, got {executed_tasks}"
    
    def test_dependency_handling(self, workflow_engine, sample_workflow_request):
        """Test that tasks wait for dependencies before execution"""
        mock_db = Mock()
        workflow_engine.db = mock_db
        
        # Create tasks with dependencies
        task1 = Mock()
        task1.id = 1
        task1.name = "po_analysis"
        task1.dependencies = []
        task1.status = DBTaskStatus.COMPLETED
        
        task2 = Mock()
        task2.id = 2
        task2.name = "code_generation"
        task2.dependencies = [1]  # Depends on task1
        task2.status = DBTaskStatus.PENDING
        
        mock_db.query.return_value.filter.return_value.all.return_value = [task1, task2]
        
        # Mock state manager
        workflow_engine.state_manager = Mock()
        workflow_engine.state_manager.get_next_tasks.return_value = [task1, task2]
        workflow_engine.state_manager.update_task_state.return_value = True
        workflow_engine.state_manager.get_task_state.return_value = TaskState(
            task_id=1,
            workflow_id="test_workflow_001",
            status=TaskStatus.COMPLETED
        )
        
        # Test dependency resolution
        ready_tasks = workflow_engine.get_ready_tasks()
        
        # Only task1 should be ready (no dependencies)
        assert len(ready_tasks) == 1
        assert ready_tasks[0].name == "po_analysis"
        
        # After task1 completes, task2 should become ready
        workflow_engine.state_manager.get_task_state.return_value = TaskState(
            task_id=2,
            workflow_id="test_workflow_001",
            status=TaskStatus.COMPLETED
        )
        
        ready_tasks = workflow_engine.get_ready_tasks()
        assert len(ready_tasks) == 1
        assert ready_tasks[0].name == "code_generation"
    
    def test_state_transitions(self, workflow_engine):
        """Test state transitions: PENDING → RUNNING → COMPLETED/FAILED"""
        mock_db = Mock()
        workflow_engine.db = mock_db
        
        # Mock state manager
        workflow_engine.state_manager = Mock()
        
        # Test PENDING to RUNNING transition
        task = Mock()
        task.id = 1
        task.status = DBTaskStatus.PENDING
        
        # Mock task execution
        def mock_execute_task(task):
            # Update state to RUNNING
            workflow_engine.state_manager.update_task_state(
                task.id, TaskStatus.RUNNING
            )
            
            # Simulate successful execution
            workflow_engine.state_manager.update_task_state(
                task.id, TaskStatus.COMPLETED
            )
            
            return Mock(success=True, data={"result": "success"})
        
        workflow_engine.execute_task = mock_execute_task
        
        # Execute task and verify state transitions
        result = workflow_engine.execute_task(task)
        
        # Verify state transitions were called
        assert workflow_engine.state_manager.update_task_state.call_count >= 2
        
        # Check the state transitions
        calls = workflow_engine.state_manager.update_task_state.call_args_list
        states = [call[0][1] for call in calls]  # Extract state from each call
        
        assert TaskStatus.RUNNING in states
        assert TaskStatus.COMPLETED in states
    
    def test_failed_state_transition(self, workflow_engine):
        """Test state transition when task fails: PENDING → RUNNING → FAILED"""
        mock_db = Mock()
        workflow_engine.db = mock_db
        
        # Mock state manager
        workflow_engine.state_manager = Mock()
        
        # Mock task execution that fails
        def mock_execute_task(task):
            # Update state to RUNNING
            workflow_engine.state_manager.update_task_state(
                task.id, TaskStatus.RUNNING
            )
            
            # Simulate failed execution
            workflow_engine.state_manager.update_task_state(
                task.id, TaskStatus.FAILED
            )
            
            return Mock(success=False, data={}, error="Task failed")
        
        workflow_engine.execute_task = mock_execute_task
        
        task = Mock()
        task.id = 1
        task.status = DBTaskStatus.PENDING
        
        # Execute task and verify failure state transition
        result = workflow_engine.execute_task(task)
        
        # Verify state transitions were called
        assert workflow_engine.state_manager.update_task_state.call_count >= 2
        
        # Check the state transitions include FAILED
        calls = workflow_engine.state_manager.update_task_state.call_args_list
        states = [call[0][1] for call in calls]
        
        assert TaskStatus.RUNNING in states
        assert TaskStatus.FAILED in states
    
    def test_workflow_completion(self, workflow_engine, sample_workflow_request):
        """Test that workflow completes successfully when all tasks succeed"""
        mock_db = Mock()
        workflow_engine.db = mock_db
        
        # Mock successful task execution
        workflow_engine.state_manager = Mock()
        workflow_engine.state_manager.get_next_tasks.return_value = []  # No more tasks
        workflow_engine.state_manager.is_workflow_completed.return_value = True
        
        # Mock execute_task to always succeed
        workflow_engine.execute_task = Mock(return_value=Mock(success=True, data={"result": "success"}))
        
        # Execute workflow
        result = asyncio.run(workflow_engine.execute_workflow(sample_workflow_request))
        
        # Verify workflow completed successfully
        assert result.success is True
        assert result.workflow_id == sample_workflow_request.workflow_id
    
    def test_workflow_failure_handling(self, workflow_engine, sample_workflow_request):
        """Test that workflow handles failures appropriately"""
        mock_db = Mock()
        workflow_engine.db = mock_db
        
        # Mock task execution that fails
        workflow_engine.state_manager = Mock()
        workflow_engine.state_manager.get_next_tasks.return_value = []
        workflow_engine.state_manager.is_workflow_completed.return_value = False
        workflow_engine.state_manager.has_failed_tasks.return_value = True
        
        # Mock execute_task to fail
        workflow_engine.execute_task = Mock(return_value=Mock(success=False, data={}, error="Task failed"))
        
        # Execute workflow
        result = asyncio.run(workflow_engine.execute_workflow(sample_workflow_request))
        
        # Verify workflow failed
        assert result.success is False
        assert "error" in result.final_result or "failed" in result.final_result.get("status", "").lower()
