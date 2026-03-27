import pytest
from unittest.mock import Mock, patch
from tools.labops.provision_environment_tool import ProvisionEnvironmentTool, ProvisionEnvironmentInput
from tools.labops.check_environment_status_tool import CheckEnvironmentStatusTool, CheckEnvironmentStatusInput
from tools.labops.incident_handler_tool import IncidentHandlerTool, IncidentHandlerInput
from tools.base_tool import ToolInput, ToolOutput
from core.services_registry import ServicesRegistry

class TestLabOpsTools:
    """Test suite for LabOps tools"""
    
    @pytest.fixture
    def mock_services_registry(self):
        """Mock services registry"""
        return Mock(spec=ServicesRegistry)
    
    @pytest.fixture
    def provision_tool(self, mock_services_registry):
        """Create provision environment tool"""
        return ProvisionEnvironmentTool(mock_services_registry)
    
    @pytest.fixture
    def status_tool(self, mock_services_registry):
        """Create check environment status tool"""
        return CheckEnvironmentStatusTool(mock_services_registry)
    
    @pytest.fixture
    def incident_tool(self, mock_services_registry):
        """Create incident handler tool"""
        return IncidentHandlerTool(mock_services_registry)
    
    @pytest.fixture
    def sample_provision_input(self):
        """Sample provision environment input"""
        return ToolInput(
            data={
                "environment_name": "test_env_001",
                "resource_type": "container"
            },
            workflow_id="test_workflow_001"
        )
    
    @pytest.fixture
    def sample_status_input(self):
        """Sample check status input"""
        return ToolInput(
            data={
                "environment_id": "env_12345678"
            },
            workflow_id="test_workflow_001"
        )
    
    @pytest.fixture
    def sample_incident_input(self):
        """Sample incident handler input"""
        return ToolInput(
            data={
                "environment_id": "env_12345678",
                "issue_type": "high_cpu_usage"
            },
            workflow_id="test_workflow_001"
        )
    
    def test_provision_tool_returns_environment_id(self, provision_tool, sample_provision_input):
        """Test that provision tool returns environment_id"""
        # Mock the internal execution
        expected_env_id = "env_12345678"
        
        with patch.object(provision_tool, '_execute_internal') as mock_execute:
            mock_execute.return_value = ToolOutput(
                success=True,
                data={
                    "environment_id": expected_env_id,
                    "status": "RUNNING",
                    "resource_type": "container",
                    "created_at": "2024-03-27T10:00:00Z"
                }
            )
            
            # Execute tool
            result = provision_tool.execute(sample_provision_input)
            
            # Verify results
            assert result.success is True
            assert "environment_id" in result.data
            assert result.data["environment_id"] == expected_env_id
            assert result.data["status"] == "RUNNING"
            assert result.data["resource_type"] == "container"
    
    def test_provision_tool_invalid_resource_type(self, provision_tool, sample_provision_input):
        """Test provision tool with invalid resource type"""
        # Create input with invalid resource type
        invalid_input = ToolInput(
            data={
                "environment_name": "test_env_001",
                "resource_type": "invalid_type"
            },
            workflow_id="test_workflow_001"
        )
        
        with patch.object(provision_tool, '_execute_internal') as mock_execute:
            mock_execute.return_value = ToolOutput(
                success=False,
                data={},
                error="Invalid resource type. Must be one of: cpu, gpu, container"
            )
            
            # Execute tool
            result = provision_tool.execute(invalid_input)
            
            # Verify failure
            assert result.success is False
            assert "Invalid resource type" in result.error
    
    def test_provision_tool_missing_fields(self, provision_tool):
        """Test provision tool with missing required fields"""
        # Create input with missing fields
        incomplete_input = ToolInput(
            data={
                "environment_name": "test_env_001"
                # Missing resource_type
            },
            workflow_id="test_workflow_001"
        )
        
        with patch.object(provision_tool, '_execute_internal') as mock_execute:
            mock_execute.return_value = ToolOutput(
                success=False,
                data={},
                error="Missing required fields: environment_name, resource_type"
            )
            
            # Execute tool
            result = provision_tool.execute(incomplete_input)
            
            # Verify failure
            assert result.success is False
            assert "Missing required fields" in result.error
    
    def test_status_tool_returns_valid_status(self, status_tool, sample_status_input):
        """Test that status tool returns valid status"""
        # Mock the internal execution
        with patch.object(status_tool, '_execute_internal') as mock_execute:
            mock_execute.return_value = ToolOutput(
                success=True,
                data={
                    "environment_id": "env_12345678",
                    "status": "RUNNING",
                    "cpu_usage": 45.2,
                    "memory_usage": 67.8,
                    "last_check": "2024-03-27T10:05:00Z"
                }
            )
            
            # Execute tool
            result = status_tool.execute(sample_status_input)
            
            # Verify results
            assert result.success is True
            assert result.data["status"] in ["RUNNING", "STOPPED", "FAILED", "PENDING"]
            assert "cpu_usage" in result.data
            assert "memory_usage" in result.data
            assert "last_check" in result.data
    
    def test_status_tool_nonexistent_environment(self, status_tool):
        """Test status tool with non-existent environment"""
        # Create input with non-existent environment
        invalid_input = ToolInput(
            data={
                "environment_id": "nonexistent_env"
            },
            workflow_id="test_workflow_001"
        )
        
        with patch.object(status_tool, '_execute_internal') as mock_execute:
            mock_execute.return_value = ToolOutput(
                success=False,
                data={},
                error="Environment not found: nonexistent_env"
            )
            
            # Execute tool
            result = status_tool.execute(invalid_input)
            
            # Verify failure
            assert result.success is False
            assert "Environment not found" in result.error
    
    def test_incident_tool_handles_failure(self, incident_tool, sample_incident_input):
        """Test that incident tool handles failure scenarios"""
        # Mock the internal execution
        with patch.object(incident_tool, '_execute_internal') as mock_execute:
            mock_execute.return_value = ToolOutput(
                success=True,
                data={
                    "environment_id": "env_12345678",
                    "issue_type": "high_cpu_usage",
                    "status": "RESOLVED",
                    "action_taken": "Scaled down container instances",
                    "resolution_time": "2024-03-27T10:10:00Z"
                }
            )
            
            # Execute tool
            result = incident_tool.execute(sample_incident_input)
            
            # Verify results
            assert result.success is True
            assert result.data["status"] in ["RESOLVED", "IN_PROGRESS", "FAILED"]
            assert "action_taken" in result.data
            assert "resolution_time" in result.data
    
    def test_incident_tool_unsupported_issue_type(self, incident_tool):
        """Test incident tool with unsupported issue type"""
        # Create input with unsupported issue type
        invalid_input = ToolInput(
            data={
                "environment_id": "env_12345678",
                "issue_type": "unsupported_issue"
            },
            workflow_id="test_workflow_001"
        )
        
        with patch.object(incident_tool, '_execute_internal') as mock_execute:
            mock_execute.return_value = ToolOutput(
                success=False,
                data={},
                error="Unsupported issue type. Supported types: high_cpu_usage, high_memory_usage, disk_space_full, network_failure"
            )
            
            # Execute tool
            result = incident_tool.execute(invalid_input)
            
            # Verify failure
            assert result.success is False
            assert "Unsupported issue type" in result.error
    
    def test_provision_tool_gpu_resource(self, provision_tool):
        """Test provision tool with GPU resource type"""
        # Create input for GPU provisioning
        gpu_input = ToolInput(
            data={
                "environment_name": "gpu_test_env",
                "resource_type": "gpu"
            },
            workflow_id="test_workflow_001"
        )
        
        with patch.object(provision_tool, '_execute_internal') as mock_execute:
            mock_execute.return_value = ToolOutput(
                success=True,
                data={
                    "environment_id": "env_gpu_12345678",
                    "status": "RUNNING",
                    "resource_type": "gpu",
                    "gpu_count": 2,
                    "gpu_memory": "16GB",
                    "created_at": "2024-03-27T10:00:00Z"
                }
            )
            
            # Execute tool
            result = provision_tool.execute(gpu_input)
            
            # Verify GPU-specific fields
            assert result.success is True
            assert result.data["resource_type"] == "gpu"
            assert "gpu_count" in result.data
            assert "gpu_memory" in result.data
    
    def test_status_tool_different_statuses(self, status_tool, sample_status_input):
        """Test status tool returns different valid statuses"""
        valid_statuses = ["RUNNING", "STOPPED", "FAILED", "PENDING"]
        
        for status in valid_statuses:
            with patch.object(status_tool, '_execute_internal') as mock_execute:
                mock_execute.return_value = ToolOutput(
                    success=True,
                    data={
                        "environment_id": "env_12345678",
                        "status": status,
                        "last_check": "2024-03-27T10:05:00Z"
                    }
                )
                
                # Execute tool
                result = status_tool.execute(sample_status_input)
                
                # Verify status is valid
                assert result.success is True
                assert result.data["status"] == status
    
    def test_incident_tool_different_issue_types(self, incident_tool, sample_incident_input):
        """Test incident tool handles different issue types"""
        issue_types = ["high_cpu_usage", "high_memory_usage", "disk_space_full", "network_failure"]
        
        for issue_type in issue_types:
            # Update input with current issue type
            incident_input = ToolInput(
                data={
                    "environment_id": "env_12345678",
                    "issue_type": issue_type
                },
                workflow_id="test_workflow_001"
            )
            
            with patch.object(incident_tool, '_execute_internal') as mock_execute:
                mock_execute.return_value = ToolOutput(
                    success=True,
                    data={
                        "environment_id": "env_12345678",
                        "issue_type": issue_type,
                        "status": "RESOLVED",
                        "action_taken": f"Handled {issue_type}",
                        "resolution_time": "2024-03-27T10:10:00Z"
                    }
                )
                
                # Execute tool
                result = incident_tool.execute(incident_input)
                
                # Verify issue type handling
                assert result.success is True
                assert result.data["issue_type"] == issue_type
    
    def test_tool_cost_tracking(self, provision_tool, sample_provision_input):
        """Test that tools track costs correctly"""
        # Mock cost service
        mock_cost_service = Mock()
        provision_tool.get_cost_service = Mock(return_value=mock_cost_service)
        
        with patch.object(provision_tool, '_execute_internal') as mock_execute:
            mock_execute.return_value = ToolOutput(
                success=True,
                data={"environment_id": "env_12345678", "status": "RUNNING"}
            )
            
            # Execute tool
            result = provision_tool.execute(sample_provision_input)
            
            # Verify cost tracking was called
            provision_tool.get_cost_service.assert_called_once()
            mock_cost_service.log_infrastructure_cost.assert_called_once_with(
                workflow_id=sample_provision_input.workflow_id,
                resource_type="container",
                operation="execute",
                quantity=1
            )
    
    def test_tool_cost_tracking_on_failure(self, status_tool, sample_status_input):
        """Test that tools track costs even on failure"""
        # Mock cost service
        mock_cost_service = Mock()
        status_tool.get_cost_service = Mock(return_value=mock_cost_service)
        
        with patch.object(status_tool, '_execute_internal') as mock_execute:
            mock_execute.return_value = ToolOutput(
                success=False,
                data={},
                error="Environment not found"
            )
            
            # Execute tool
            result = status_tool.execute(sample_status_input)
            
            # Verify cost tracking was called even on failure
            status_tool.get_cost_service.assert_called_once()
            mock_cost_service.log_infrastructure_cost.assert_called_once_with(
                workflow_id=sample_status_input.workflow_id,
                resource_type="container",
                operation="failed",
                quantity=1
            )
