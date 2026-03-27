import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock
import json

from api.main import app

class TestAPI:
    """
Test suite for VivanAI API endpoints
"""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    def test_root_endpoint(self, client):
        """Test root endpoint"""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "message" in data
        assert "VivanAI" in data["message"]
        assert "version" in data
        assert "features" in data
        assert "endpoints" in data
        
        # Check features
        features = data["features"]
        assert "DAG-based workflow execution" in features
        assert "Tool-based agent architecture" in features
        assert "Approval system" in features
        
        # Check endpoints
        endpoints = data["endpoints"]
        assert "/run-workflow" in endpoints.values()
    
    def test_health_endpoint(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "healthy"
        assert data["platform"] == "VivanAI"
        assert data["version"] == "2.0.0"
    
    def test_run_workflow_success(self, client):
        """Test successful workflow execution"""
        request_data = {
            "requirement": "Build a simple calculator function"
        }
        
        response = client.post("/run-workflow", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] is True
        assert "workflow_id" in data
        assert "final_result" in data
        assert "execution_logs" in data
        assert data["workflow_id"] is not None
        
        # Check execution logs
        logs = data["execution_logs"]
        assert len(logs) == 3  # PO, Dev, QA
        
        # Check that all steps succeeded
        for log in logs:
            assert log["status"] == "SUCCESS"
            assert "task_id" in log
            assert "task_name" in log
            assert "agent" in log
            assert "execution_time" in log
    
    def test_run_workflow_empty_requirement(self, client):
        """Test workflow with empty requirement"""
        request_data = {
            "requirement": ""
        }
        
        response = client.post("/run-workflow", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        
        # Should handle gracefully
        assert data["success"] is False
        assert "error" in data
        assert "workflow_id" in data
    
    def test_run_workflow_invalid_json(self, client):
        """Test workflow with invalid JSON"""
        response = client.post(
            "/run-workflow",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 422  # Validation error
    
    def test_run_workflow_missing_requirement(self, client):
        """Test workflow with missing requirement field"""
        request_data = {}
        
        response = client.post("/run-workflow", json=request_data)
        
        assert response.status_code == 422  # Validation error
    
    def test_get_workflow_status(self, client):
        """Test getting workflow status"""
        # First run a workflow
        request_data = {
            "requirement": "Build a test function"
        }
        
        run_response = client.post("/run-workflow", json=request_data)
        assert run_response.status_code == 200
        
        workflow_id = run_response.json()["workflow_id"]
        
        # Get workflow status
        status_response = client.get(f"/workflow/{workflow_id}/status")
        
        assert status_response.status_code == 200
        status_data = status_response.json()
        
        assert "workflow_id" in status_data
        assert "total_tasks" in status_data
        assert "status_counts" in status_data
        assert "is_completed" in status_data
        assert "ready_tasks" in status_data
        
        assert status_data["workflow_id"] == workflow_id
        assert status_data["total_tasks"] == 3
        assert status_data["is_completed"] is True
    
    def test_get_workflow_status_invalid_id(self, client):
        """Test getting workflow status with invalid ID"""
        response = client.get("/workflow/invalid-id/status")
        
        assert response.status_code == 500  # Should handle gracefully
    
    def test_get_workflow_logs(self, client):
        """Test getting workflow logs"""
        # First run a workflow
        request_data = {
            "requirement": "Build a logging test function"
        }
        
        run_response = client.post("/run-workflow", json=request_data)
        assert run_response.status_code == 200
        
        workflow_id = run_response.json()["workflow_id"]
        
        # Get workflow logs
        logs_response = client.get(f"/workflow/{workflow_id}/logs")
        
        assert logs_response.status_code == 200
        logs_data = logs_response.json()
        
        assert "workflow_id" in logs_data
        assert "logs" in logs_data
        assert logs_data["workflow_id"] == workflow_id
        
        logs = logs_data["logs"]
        assert len(logs) > 0
        
        # Check log structure
        for log in logs:
            assert "id" in log
            assert "workflow_id" in log
            assert "agent_name" in log
            assert "action" in log
            assert "status" in log
            assert "timestamp" in log
            assert "duration" in log
            assert "step_name" in log
    
    def test_get_workflow_logs_invalid_id(self, client):
        """Test getting workflow logs with invalid ID"""
        response = client.get("/workflow/invalid-id/logs")
        
        assert response.status_code == 500  # Should handle gracefully
    
    def test_get_global_logs(self, client):
        """Test getting global execution logs"""
        # Run a few workflows first
        for i in range(3):
            request_data = {
                "requirement": f"Build function {i}"
            }
            client.post("/run-workflow", json=request_data)
        
        # Get global logs
        response = client.get("/logs")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "logs" in data
        logs = data["logs"]
        assert len(logs) > 0
        
        # Check log structure
        for log in logs:
            assert "id" in log
            assert "workflow_id" in log
            assert "agent_name" in log
            assert "action" in log
            assert "status" in log
            assert "timestamp" in log
            assert "duration" in log
            assert "step_name" in log
    
    def test_cors_headers(self, client):
        """Test CORS headers are present"""
        response = client.options("/run-workflow")
        
        # Check for CORS headers
        assert "access-control-allow-origin" in response.headers
        assert "access-control-allow-methods" in response.headers
        assert "access-control-allow-headers" in response.headers
    
    def test_api_response_format(self, client):
        """Test API response format consistency"""
        # Test root endpoint
        response = client.get("/")
        assert response.headers["content-type"] == "application/json"
        
        # Test health endpoint
        response = client.get("/health")
        assert response.headers["content-type"] == "application/json"
        
        # Test workflow execution
        request_data = {"requirement": "Test function"}
        response = client.post("/run-workflow", json=request_data)
        assert response.headers["content-type"] == "application/json"
    
    def test_workflow_execution_performance(self, client):
        """Test workflow execution performance"""
        import time
        
        request_data = {
            "requirement": "Build a performance test function"
        }
        
        start_time = time.time()
        response = client.post("/run-workflow", json=request_data)
        end_time = time.time()
        
        assert response.status_code == 200
        
        # Should complete within reasonable time (adjust as needed)
        execution_time = end_time - start_time
        assert execution_time < 30.0  # 30 seconds max
        
        data = response.json()
        assert data["success"] is True
        
        # Check that execution times are logged
        logs = data["execution_logs"]
        for log in logs:
            assert "execution_time" in log
            assert isinstance(log["execution_time"], (int, float))
            assert log["execution_time"] >= 0
    
    def test_concurrent_workflow_execution(self, client):
        """Test concurrent workflow execution"""
        import threading
        import time
        
        results = []
        
        def run_workflow(index):
            request_data = {
                "requirement": f"Build concurrent function {index}"
            }
            response = client.post("/run-workflow", json=request_data)
            results.append(response.json())
        
        # Run multiple workflows concurrently
        threads = []
        for i in range(3):
            thread = threading.Thread(target=run_workflow, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # Check results
        assert len(results) == 3
        
        # All should succeed
        for result in results:
            assert result["success"] is True
            assert "workflow_id" in result
            assert len(result["execution_logs"]) == 3
        
        # All should have different workflow IDs
        workflow_ids = [result["workflow_id"] for result in results]
        assert len(set(workflow_ids)) == 3
