import pytest
from state.task_state import TaskStateManager, TaskStateTransition, TaskStatus
from db.models import Task

class TestTaskStateTransition:
    """Test TaskStateTransition functionality"""
    
    def test_valid_transitions(self):
        """Test valid state transitions"""
        assert TaskStateTransition.is_valid_transition(TaskStatus.PENDING, TaskStatus.RUNNING)
        assert TaskStateTransition.is_valid_transition(TaskStatus.RUNNING, TaskStatus.COMPLETED)
        assert TaskStateTransition.is_valid_transition(TaskStatus.RUNNING, TaskStatus.FAILED)
        assert TaskStateTransition.is_valid_transition(TaskStatus.FAILED, TaskStatus.PENDING)
    
    def test_invalid_transitions(self):
        """Test invalid state transitions"""
        assert not TaskStateTransition.is_valid_transition(TaskStatus.COMPLETED, TaskStatus.PENDING)
        assert not TaskStateTransition.is_valid_transition(TaskStatus.COMPLETED, TaskStatus.RUNNING)
        assert not TaskStateTransition.is_valid_transition(TaskStatus.PENDING, TaskStatus.COMPLETED)
        assert not TaskStateTransition.is_valid_transition(TaskStatus.FAILED, TaskStatus.COMPLETED)

class TestTaskStateManager:
    """Test TaskStateManager functionality"""
    
    @pytest.fixture
    def state_manager(self, db_session):
        return TaskStateManager(db_session)
    
    def test_create_task(self, state_manager, sample_task_data):
        """Test creating a task"""
        task = state_manager.create_task(**sample_task_data)
        
        assert task.id is not None
        assert task.workflow_id == sample_task_data["workflow_id"]
        assert task.name == sample_task_data["name"]
        assert task.status == TaskStatus.PENDING
        assert task.assigned_agent == sample_task_data["assigned_agent"]
        assert task.dependencies == sample_task_data["dependencies"]
        assert task.step_order == sample_task_data["step_order"]
    
    def test_transition_state_valid(self, state_manager, sample_task_data):
        """Test valid state transition"""
        task = state_manager.create_task(**sample_task_data)
        
        # Transition PENDING -> RUNNING
        success = state_manager.transition_state(task.id, TaskStatus.RUNNING)
        
        assert success is True
        
        # Refresh task from database
        state_manager.db.refresh(task)
        assert task.status == TaskStatus.RUNNING
    
    def test_transition_state_invalid(self, state_manager, sample_task_data):
        """Test invalid state transition"""
        task = state_manager.create_task(**sample_task_data)
        
        # Try invalid transition PENDING -> COMPLETED
        with pytest.raises(ValueError, match="Invalid state transition"):
            state_manager.transition_state(task.id, TaskStatus.COMPLETED)
    
    def test_transition_state_with_output(self, state_manager, sample_task_data):
        """Test state transition with output data"""
        task = state_manager.create_task(**sample_task_data)
        
        output_data = {"result": "success", "metrics": {"time": 100}}
        success = state_manager.transition_state(
            task.id, 
            TaskStatus.COMPLETED, 
            output=output_data
        )
        
        assert success is True
        
        # Refresh task from database
        state_manager.db.refresh(task)
        assert task.status == TaskStatus.COMPLETED
        assert task.output == output_data
    
    def test_get_ready_tasks_no_dependencies(self, state_manager):
        """Test getting ready tasks with no dependencies"""
        # Create tasks with no dependencies
        task1 = state_manager.create_task(
            workflow_id="test-workflow",
            name="Task 1",
            assigned_agent="Agent 1",
            dependencies=[],
            step_order=1
        )
        task2 = state_manager.create_task(
            workflow_id="test-workflow",
            name="Task 2",
            assigned_agent="Agent 2",
            dependencies=[],
            step_order=2
        )
        
        ready_tasks = state_manager.get_ready_tasks("test-workflow")
        
        assert len(ready_tasks) == 2
        assert ready_tasks[0].step_order == 1  # Should be sorted by step_order
        assert ready_tasks[1].step_order == 2
    
    def test_get_ready_tasks_with_dependencies(self, state_manager):
        """Test getting ready tasks with dependencies"""
        # Create dependent tasks
        task1 = state_manager.create_task(
            workflow_id="test-workflow",
            name="Task 1",
            assigned_agent="Agent 1",
            dependencies=[],
            step_order=1
        )
        task2 = state_manager.create_task(
            workflow_id="test-workflow",
            name="Task 2",
            assigned_agent="Agent 2",
            dependencies=[task1.id],
            step_order=2
        )
        
        # Initially, only task1 should be ready
        ready_tasks = state_manager.get_ready_tasks("test-workflow")
        assert len(ready_tasks) == 1
        assert ready_tasks[0].id == task1.id
        
        # Complete task1
        state_manager.transition_state(task1.id, TaskStatus.COMPLETED)
        
        # Now task2 should be ready
        ready_tasks = state_manager.get_ready_tasks("test-workflow")
        assert len(ready_tasks) == 1
        assert ready_tasks[0].id == task2.id
    
    def test_get_ready_tasks_incomplete_dependencies(self, state_manager):
        """Test getting ready tasks with incomplete dependencies"""
        # Create dependent tasks
        task1 = state_manager.create_task(
            workflow_id="test-workflow",
            name="Task 1",
            assigned_agent="Agent 1",
            dependencies=[],
            step_order=1
        )
        task2 = state_manager.create_task(
            workflow_id="test-workflow",
            name="Task 2",
            assigned_agent="Agent 2",
            dependencies=[task1.id],
            step_order=2
        )
        
        # Fail task1
        state_manager.transition_state(task1.id, TaskStatus.FAILED)
        
        # task2 should not be ready
        ready_tasks = state_manager.get_ready_tasks("test-workflow")
        assert len(ready_tasks) == 0
    
    def test_get_workflow_tasks(self, state_manager):
        """Test getting all tasks for a workflow"""
        # Create multiple tasks
        task1 = state_manager.create_task(
            workflow_id="test-workflow",
            name="Task 1",
            assigned_agent="Agent 1",
            dependencies=[],
            step_order=1
        )
        task2 = state_manager.create_task(
            workflow_id="test-workflow",
            name="Task 2",
            assigned_agent="Agent 2",
            dependencies=[],
            step_order=2
        )
        
        tasks = state_manager.get_workflow_tasks("test-workflow")
        
        assert len(tasks) == 2
        task_ids = [task.id for task in tasks]
        assert task1.id in task_ids
        assert task2.id in task_ids
    
    def test_is_workflow_completed(self, state_manager):
        """Test checking if workflow is completed"""
        # Create tasks
        task1 = state_manager.create_task(
            workflow_id="test-workflow",
            name="Task 1",
            assigned_agent="Agent 1",
            dependencies=[],
            step_order=1
        )
        task2 = state_manager.create_task(
            workflow_id="test-workflow",
            name="Task 2",
            assigned_agent="Agent 2",
            dependencies=[],
            step_order=2
        )
        
        # Initially not completed
        assert not state_manager.is_workflow_completed("test-workflow")
        
        # Complete one task
        state_manager.transition_state(task1.id, TaskStatus.COMPLETED)
        assert not state_manager.is_workflow_completed("test-workflow")
        
        # Complete all tasks
        state_manager.transition_state(task2.id, TaskStatus.COMPLETED)
        assert state_manager.is_workflow_completed("test-workflow")
    
    def test_get_workflow_status(self, state_manager):
        """Test getting workflow status"""
        # Create tasks with different statuses
        task1 = state_manager.create_task(
            workflow_id="test-workflow",
            name="Task 1",
            assigned_agent="Agent 1",
            dependencies=[],
            step_order=1
        )
        task2 = state_manager.create_task(
            workflow_id="test-workflow",
            name="Task 2",
            assigned_agent="Agent 2",
            dependencies=[],
            step_order=2
        )
        
        # Complete one task, fail another
        state_manager.transition_state(task1.id, TaskStatus.COMPLETED)
        state_manager.transition_state(task2.id, TaskStatus.FAILED)
        
        status = state_manager.get_workflow_status("test-workflow")
        
        assert status["workflow_id"] == "test-workflow"
        assert status["total_tasks"] == 2
        assert status["status_counts"][TaskStatus.COMPLETED.value] == 1
        assert status["status_counts"][TaskStatus.FAILED.value] == 1
        assert status["status_counts"][TaskStatus.PENDING.value] == 0
        assert status["status_counts"][TaskStatus.RUNNING.value] == 0
        assert status["is_completed"] is True
        assert status["ready_tasks"] == 0
    
    def test_reset_failed_tasks(self, state_manager):
        """Test resetting failed tasks to pending"""
        # Create tasks
        task1 = state_manager.create_task(
            workflow_id="test-workflow",
            name="Task 1",
            assigned_agent="Agent 1",
            dependencies=[],
            step_order=1
        )
        task2 = state_manager.create_task(
            workflow_id="test-workflow",
            name="Task 2",
            assigned_agent="Agent 2",
            dependencies=[],
            step_order=2
        )
        
        # Fail both tasks
        state_manager.transition_state(task1.id, TaskStatus.FAILED)
        state_manager.transition_state(task2.id, TaskStatus.FAILED)
        
        # Reset failed tasks
        reset_count = state_manager.reset_failed_tasks("test-workflow")
        
        assert reset_count == 2
        
        # Check that tasks are now pending
        status = state_manager.get_workflow_status("test-workflow")
        assert status["status_counts"][TaskStatus.FAILED.value] == 0
        assert status["status_counts"][TaskStatus.PENDING.value] == 2
