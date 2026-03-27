import pytest
from unittest.mock import Mock, AsyncMock
from agents.flows.dag_workflow import DAGWorkflow, WorkflowRequest
from agents.roles.base_agent import AgentInput, AgentOutput
from db.models import Task, TaskStatus

class TestDAGWorkflowIntegration:
    """Test DAG workflow integration"""
    
    @pytest.fixture
    def workflow(self, db_session):
        return DAGWorkflow(db_session)
    
    @pytest.fixture
    def workflow_request(self):
        return WorkflowRequest(requirement="Build a simple calculator function")
    
    @pytest.mark.asyncio
    async def test_complete_workflow_execution(self, workflow, workflow_request):
        """Test complete workflow execution from start to finish"""
        result = await workflow.execute_workflow(workflow_request)
        
        # Check basic response structure
        assert result.success is True
        assert result.workflow_id is not None
        assert len(result.execution_logs) > 0
        assert "final_result" in result.final_result
        
        # Check that all three steps were executed
        step_names = [log["task_name"] for log in result.execution_logs]
        assert "PO Analysis" in step_names
        assert "Development" in step_names
        assert "QA Testing" in step_names
        
        # Check that all steps succeeded
        assert all(log["status"] == "SUCCESS" for log in result.execution_logs)
        
        # Check workflow completion
        workflow_status = workflow.get_workflow_status(result.workflow_id)
        assert workflow_status["is_completed"] is True
        assert workflow_status["total_tasks"] == 3
        assert workflow_status["status_counts"][TaskStatus.COMPLETED.value] == 3
    
    @pytest.mark.asyncio
    async def test_workflow_task_dependencies(self, workflow, workflow_request):
        """Test that workflow respects task dependencies"""
        result = await workflow.execute_workflow(workflow_request)
        
        # Get all tasks for the workflow
        tasks = workflow.state_manager.get_workflow_tasks(result.workflow_id)
        
        # Should have exactly 3 tasks
        assert len(tasks) == 3
        
        # Check task names and dependencies
        po_task = next((t for t in tasks if t.assigned_agent == "PO Agent"), None)
        dev_task = next((t for t in tasks if t.assigned_agent == "Dev Agent"), None)
        qa_task = next((t for t in tasks if t.assigned_agent == "QA Agent"), None)
        
        assert po_task is not None
        assert dev_task is not None
        assert qa_task is not None
        
        # Check dependencies
        assert po_task.dependencies == []  # PO has no dependencies
        assert dev_task.dependencies == [po_task.id]  # Dev depends on PO
        assert qa_task.dependencies == [dev_task.id]  # QA depends on Dev
        
        # Check step order
        assert po_task.step_order == 1
        assert dev_task.step_order == 2
        assert qa_task.step_order == 3
    
    @pytest.mark.asyncio
    async def test_workflow_memory_integration(self, workflow, workflow_request):
        """Test that workflow properly uses memory system"""
        result = await workflow.execute_workflow(workflow_request)
        
        # Check that memory was created
        po_memory = workflow.memory_service.retrieve(
            result.workflow_id, 
            "po_analysis_result"
        )
        assert po_memory is not None
        assert "user_story" in po_memory
        
        code_memory = workflow.memory_service.retrieve(
            result.workflow_id,
            "code_generation_result"
        )
        assert code_memory is not None
        assert "generated_code" in code_memory
        
        qa_memory = workflow.memory_service.retrieve(
            result.workflow_id,
            "qa_testing_result"
        )
        assert qa_memory is not None
        assert "qa_report" in qa_memory
        
        # Check initial requirement memory
        req_memory = workflow.memory_service.retrieve(
            result.workflow_id,
            "initial_requirement"
        )
        assert req_memory is not None
        assert req_memory["requirement"] == workflow_request.requirement
    
    @pytest.mark.asyncio
    async def test_workflow_approval_integration(self, workflow, workflow_request):
        """Test that workflow properly uses approval system"""
        result = await workflow.execute_workflow(workflow_request)
        
        # Get all approvals for the workflow
        from db.models import Approval
        approvals = workflow.db.query(Approval).filter(
            Approval.workflow_id == result.workflow_id
        ).all()
        
        # Should have approvals for tool executions
        assert len(approvals) >= 3  # At least one for each agent
        
        # Check that approvals are marked as approved
        approved_count = sum(1 for app in approvals if app.status.value == "APPROVED")
        assert approved_count >= 3
    
    @pytest.mark.asyncio
    async def test_workflow_logging_integration(self, workflow, workflow_request):
        """Test that workflow creates proper logs"""
        result = await workflow.execute_workflow(workflow_request)
        
        # Get workflow logs
        logs = workflow.get_workflow_logs(result.workflow_id)
        
        # Should have logs for all steps
        assert len(logs) > 0
        
        # Check log structure
        for log in logs:
            assert log["workflow_id"] == result.workflow_id
            assert log["agent_name"] in ["PO Agent", "Dev Agent", "QA Agent"]
            assert log["status"] in ["SUCCESS", "FAILURE"]
            assert log["timestamp"] is not None
            assert log["duration"] is not None
            assert log["step_name"] is not None
    
    @pytest.mark.asyncio
    async def test_workflow_error_handling(self, workflow):
        """Test workflow error handling with invalid input"""
        # Test with empty requirement
        invalid_request = WorkflowRequest(requirement="")
        
        result = await workflow.execute_workflow(invalid_request)
        
        # Should fail gracefully
        assert result.success is False
        assert result.error is not None
        assert result.workflow_id is not None  # Still creates workflow ID
    
    @pytest.mark.asyncio
    async def test_workflow_state_transitions(self, workflow, workflow_request):
        """Test that workflow properly manages state transitions"""
        result = await workflow.execute_workflow(workflow_request)
        
        # Get final workflow status
        status = workflow.get_workflow_status(result.workflow_id)
        
        # All tasks should be completed
        assert status["status_counts"][TaskStatus.COMPLETED.value] == 3
        assert status["status_counts"][TaskStatus.PENDING.value] == 0
        assert status["status_counts"][TaskStatus.RUNNING.value] == 0
        assert status["status_counts"][TaskStatus.FAILED.value] == 0
    
    @pytest.mark.asyncio
    async def test_workflow_concurrent_execution(self, workflow, workflow_request):
        """Test that workflow handles concurrent execution properly"""
        # Execute multiple workflows concurrently
        import asyncio
        
        requests = [
            WorkflowRequest(requirement=f"Build calculator {i}")
            for i in range(3)
        ]
        
        results = await asyncio.gather(*[
            workflow.execute_workflow(req)
            for req in requests
        ])
        
        # All should succeed
        assert all(result.success for result in results)
        
        # All should have different workflow IDs
        workflow_ids = [result.workflow_id for result in results]
        assert len(set(workflow_ids)) == 3  # All unique
        
        # Each should have complete execution logs
        for result in results:
            assert len(result.execution_logs) == 3
            assert all(log["status"] == "SUCCESS" for log in result.execution_logs)
    
    @pytest.mark.asyncio
    async def test_workflow_memory_cleanup(self, workflow, workflow_request):
        """Test workflow memory cleanup functionality"""
        result = await workflow.execute_workflow(workflow_request)
        
        # Get memory summary
        summary = workflow.memory_service.get_memory_summary(result.workflow_id)
        
        # Should have memory entries
        assert summary["total_entries"] > 0
        assert summary["active_entries"] > 0
        
        # Test cleanup
        cleared_count = workflow.memory_service.clear_expired(result.workflow_id)
        
        # Should not clear active entries (none are expired)
        assert cleared_count == 0
        
        # Memory should still be accessible
        po_memory = workflow.memory_service.retrieve(
            result.workflow_id,
            "po_analysis_result"
        )
        assert po_memory is not None
    
    def test_workflow_status_endpoint(self, workflow, workflow_request):
        """Test workflow status endpoint functionality"""
        # This would be tested via API in real scenarios
        # Here we test the underlying method
        result = workflow.execute_workflow(workflow_request)
        
        # Get status
        status = workflow.get_workflow_status(result.workflow_id)
        
        # Check status structure
        assert "workflow_id" in status
        assert "total_tasks" in status
        assert "status_counts" in status
        assert "is_completed" in status
        assert "ready_tasks" in status
        
        # Check status values
        assert status["workflow_id"] == result.workflow_id
        assert status["total_tasks"] == 3
        assert status["is_completed"] is True
        assert status["ready_tasks"] == 0
    
    @pytest.mark.asyncio
    async def test_workflow_tools_integration(self, workflow, workflow_request):
        """Test that workflow properly integrates with tools"""
        result = await workflow.execute_workflow(workflow_request)
        
        # Check that tools were properly executed
        final_result = result.final_result
        
        # Should have QA report with test results
        if "qa_report" in final_result:
            qa_report = final_result["qa_report"]
            assert "test_results" in qa_report
            assert "code_quality" in qa_report
            assert "security_check" in qa_report
            assert "overall_status" in qa_report
