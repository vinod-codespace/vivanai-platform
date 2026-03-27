import pytest
from unittest.mock import Mock
from observability.cost.cost_calculator import CostCalculator
from observability.cost.cost_service import CostService
from observability.cost.cost_models import CostRecordCreate, CostRecord, CostSummary
from sqlalchemy.orm import Session
from datetime import datetime

class TestCostEngine:
    """Test suite for cost engine"""
    
    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return Mock(spec=Session)
    
    @pytest.fixture
    def cost_calculator(self):
        """Create cost calculator instance"""
        return CostCalculator()
    
    @pytest.fixture
    def cost_service(self, mock_db):
        """Create cost service instance"""
        return CostService(mock_db)
    
    @pytest.fixture
    def sample_cost_records(self):
        """Sample cost records for testing"""
        return [
            CostRecordCreate(
                workflow_id="test_workflow_001",
                component_type="agent",
                component_name="PO Agent",
                cost_value=1.0,
                cost_unit="units",
                quantity=1,
                unit_cost=1.0
            ),
            CostRecordCreate(
                workflow_id="test_workflow_001",
                component_type="agent",
                component_name="Dev Agent",
                cost_value=2.0,
                cost_unit="units",
                quantity=1,
                unit_cost=2.0
            ),
            CostRecordCreate(
                workflow_id="test_workflow_001",
                component_type="infrastructure",
                component_name="container_provision",
                cost_value=2.0,
                cost_unit="units",
                quantity=1,
                unit_cost=2.0
            ),
            CostRecordCreate(
                workflow_id="test_workflow_001",
                component_type="infrastructure",
                component_name="gpu_provision",
                cost_value=10.0,
                cost_unit="units",
                quantity=1,
                unit_cost=10.0
            )
        ]
    
    def test_agent_cost_calculation(self, cost_calculator):
        """Test correct cost calculation for agents"""
        # Test PO Agent cost
        po_cost_record = cost_calculator.calculate_agent_cost("PO Agent", 1000.0)  # 1 second
        
        assert po_cost_record.component_type == "agent"
        assert po_cost_record.component_name == "PO Agent"
        assert po_cost_record.cost_value == 1.0  # Base rate * 1 second multiplier
        assert po_cost_record.unit_cost == 1.0
        assert po_cost_record.quantity == 1
        
        # Test Dev Agent cost
        dev_cost_record = cost_calculator.calculate_agent_cost("Dev Agent", 2000.0)  # 2 seconds
        
        assert dev_cost_record.component_type == "agent"
        assert dev_cost_record.component_name == "Dev Agent"
        assert dev_cost_record.cost_value == 4.0  # Base rate 2.0 * 2 second multiplier
        assert dev_cost_record.unit_cost == 2.0
        assert dev_cost_record.quantity == 1
        
        # Test QA Agent cost
        qa_cost_record = cost_calculator.calculate_agent_cost("QA Agent", 1500.0)  # 1.5 seconds
        
        assert qa_cost_record.component_type == "agent"
        assert qa_cost_record.component_name == "QA Agent"
        assert qa_cost_record.cost_value == 1.5  # Base rate 1.0 * 1.5 second multiplier
        assert qa_cost_record.unit_cost == 1.0
    
    def test_infrastructure_cost_calculation(self, cost_calculator):
        """Test correct cost calculation for infrastructure"""
        # Test CPU cost
        cpu_cost_record = cost_calculator.calculate_infrastructure_cost("cpu", "provision", 2)
        
        assert cpu_cost_record.component_type == "infrastructure"
        assert cpu_cost_record.component_name == "cpu_provision"
        assert cpu_cost_record.cost_value == 2.0  # Base rate 1.0 * quantity 2 * provision multiplier 1.0
        assert cpu_cost_record.unit_cost == 1.0
        assert cpu_cost_record.quantity == 2
        
        # Test GPU cost
        gpu_cost_record = cost_calculator.calculate_infrastructure_cost("gpu", "provision", 1)
        
        assert gpu_cost_record.component_type == "infrastructure"
        assert gpu_cost_record.component_name == "gpu_provision"
        assert gpu_cost_record.cost_value == 10.0  # Base rate 10.0 * quantity 1 * provision multiplier 1.0
        assert gpu_cost_record.unit_cost == 10.0
        assert gpu_cost_record.quantity == 1
        
        # Test Container cost with incident operation
        container_incident_cost = cost_calculator.calculate_infrastructure_cost("container", "incident", 1)
        
        assert container_incident_cost.component_type == "infrastructure"
        assert container_incident_cost.component_name == "container_incident"
        assert container_incident_cost.cost_value == 4.0  # Base rate 2.0 * quantity 1 * incident multiplier 2.0
        assert container_incident_cost.unit_cost == 4.0  # Base rate * multiplier
    
    def test_workflow_cost_calculation(self, cost_calculator, sample_cost_records):
        """Test correct workflow cost calculation and breakdown"""
        workflow_id = "test_workflow_001"
        
        # Calculate workflow cost
        cost_data = cost_calculator.calculate_workflow_cost(workflow_id, sample_cost_records)
        
        # Verify total cost
        expected_total = 1.0 + 2.0 + 2.0 + 10.0  # Sum of all cost values
        assert cost_data["total_cost"] == expected_total
        assert cost_data["workflow_id"] == workflow_id
        
        # Verify agent cost
        expected_agent_cost = 1.0 + 2.0  # PO Agent + Dev Agent
        assert cost_data["agent_cost"] == expected_agent_cost
        
        # Verify infrastructure cost
        expected_infra_cost = 2.0 + 10.0  # container + gpu
        assert cost_data["infrastructure_cost"] == expected_infra_cost
        
        # Verify breakdown
        breakdown = cost_data["breakdown"]
        assert breakdown.agent_cost == expected_agent_cost
        assert breakdown.infrastructure_cost == expected_infra_cost
        
        # Verify component costs
        components = breakdown.components
        assert components["agent_PO Agent"] == 1.0
        assert components["agent_Dev Agent"] == 2.0
        assert components["infrastructure_container_provision"] == 2.0
        assert components["infrastructure_gpu_provision"] == 10.0
    
    def test_cost_insights_generation(self, cost_calculator):
        """Test cost insights generation"""
        # Create cost records with high GPU cost
        high_gpu_records = [
            CostRecordCreate(
                workflow_id="test_workflow_001",
                component_type="infrastructure",
                component_name="gpu_provision",
                cost_value=15.0,  # High GPU cost
                cost_unit="units",
                quantity=1,
                unit_cost=10.0
            )
        ]
        
        # Calculate workflow cost
        cost_data = cost_calculator.calculate_workflow_cost("test_workflow_001", high_gpu_records)
        
        # Verify insights generated
        insights = cost_data["insights"]
        assert len(insights) > 0
        
        # Check for high GPU cost insight
        gpu_insights = [insight for insight in insights if "GPU cost" in insight.message]
        assert len(gpu_insights) > 0
        assert gpu_insights[0].type == "high_cost"
        assert gpu_insights[0].component == "gpu"
    
    def test_cost_recommendations_generation(self, cost_calculator):
        """Test cost recommendations generation"""
        # Create cost records with high total cost
        high_cost_records = [
            CostRecordCreate(
                workflow_id="test_workflow_001",
                component_type="agent",
                component_name="Dev Agent",
                cost_value=5.0,  # High Dev Agent cost
                cost_unit="units",
                quantity=1,
                unit_cost=2.0
            ),
            CostRecordCreate(
                workflow_id="test_workflow_001",
                component_type="infrastructure",
                component_name="gpu_provision",
                cost_value=12.0,  # High GPU cost
                cost_unit="units",
                quantity=1,
                unit_cost=10.0
            )
        ]
        
        # Calculate workflow cost
        cost_data = cost_calculator.calculate_workflow_cost("test_workflow_001", high_cost_records)
        
        # Generate recommendations
        recommendations = CostCalculator.get_cost_recommendations(cost_data["insights"])
        
        # Verify recommendations generated
        assert len(recommendations) > 0
        
        # Check for GPU optimization recommendation
        gpu_recommendations = [rec for rec in recommendations if "GPU" in rec]
        assert len(gpu_recommendations) > 0
    
    def test_log_cost(self, cost_service, mock_db):
        """Test logging cost records"""
        # Create cost record
        cost_record = CostRecordCreate(
            workflow_id="test_workflow_001",
            component_type="agent",
            component_name="PO Agent",
            cost_value=1.0,
            cost_unit="units",
            quantity=1,
            unit_cost=1.0
        )
        
        # Mock database operations
        mock_cost_record = Mock()
        mock_cost_record.id = "cost_12345678"
        
        cost_service.db.add.return_value = None
        cost_service.db.commit.return_value = None
        cost_service.db.refresh.return_value = None
        
        with patch('observability.cost.cost_service.CostRecord') as mock_cost_class:
            mock_cost_class.return_value = mock_cost_record
            
            # Log cost
            cost_id = cost_service.log_cost(cost_record)
            
            # Verify cost was logged
            mock_cost_class.assert_called_once()
            assert mock_cost_class.call_args[1]["workflow_id"] == cost_record.workflow_id
            assert mock_cost_class.call_args[1]["component_type"] == cost_record.component_type
            assert mock_cost_class.call_args[1]["component_name"] == cost_record.component_name
            assert mock_cost_class.call_args[1]["cost_value"] == cost_record.cost_value
            
            cost_service.db.add.assert_called_once()
            cost_service.db.commit.assert_called_once()
            
            assert cost_id == mock_cost_record.id
    
    def test_log_agent_cost(self, cost_service):
        """Test logging agent cost"""
        # Mock log_cost method
        cost_service.log_cost = Mock(return_value="cost_12345678")
        
        # Log agent cost
        cost_id = cost_service.log_agent_cost("test_workflow_001", "PO Agent", 1000.0)
        
        # Verify log_cost was called with correct parameters
        cost_service.log_cost.assert_called_once()
        call_args = cost_service.log_cost.call_args[0][0]
        
        assert call_args.workflow_id == "test_workflow_001"
        assert call_args.component_type == "agent"
        assert call_args.component_name == "PO Agent"
        assert call_args.cost_value == 1.0  # PO Agent base rate * 1 second multiplier
        assert call_args.unit_cost == 1.0
    
    def test_log_infrastructure_cost(self, cost_service):
        """Test logging infrastructure cost"""
        # Mock log_cost method
        cost_service.log_cost = Mock(return_value="cost_12345678")
        
        # Log infrastructure cost
        cost_id = cost_service.log_infrastructure_cost("test_workflow_001", "gpu", "provision", 2)
        
        # Verify log_cost was called with correct parameters
        cost_service.log_cost.assert_called_once()
        call_args = cost_service.log_cost.call_args[0][0]
        
        assert call_args.workflow_id == "test_workflow_001"
        assert call_args.component_type == "infrastructure"
        assert call_args.component_name == "gpu_provision"
        assert call_args.cost_value == 20.0  # GPU base rate 10.0 * quantity 2 * provision multiplier 1.0
        assert call_args.quantity == 2
    
    def test_get_workflow_cost(self, cost_service, sample_cost_records):
        """Test getting workflow cost breakdown"""
        # Mock database query
        mock_cost_records = []
        for record in sample_cost_records:
            mock_record = Mock()
            mock_record.workflow_id = record.workflow_id
            mock_record.component_type = record.component_type
            mock_record.component_name = record.component_name
            mock_record.cost_value = record.cost_value
            mock_record.cost_unit = record.cost_unit
            mock_record.quantity = record.quantity
            mock_record.unit_cost = record.unit_cost
            mock_record.metadata = record.metadata
            mock_cost_records.append(mock_record)
        
        cost_service.db.query.return_value.filter.return_value.all.return_value = mock_cost_records
        
        # Get workflow cost
        cost_data = cost_service.get_workflow_cost("test_workflow_001")
        
        # Verify cost data
        assert cost_data is not None
        assert cost_data["workflow_id"] == "test_workflow_001"
        assert "total_cost" in cost_data
        assert "agent_cost" in cost_data
        assert "infrastructure_cost" in cost_data
        assert "breakdown" in cost_data
        assert "insights" in cost_data
    
    def test_get_workflow_cost_not_found(self, cost_service):
        """Test getting workflow cost for non-existent workflow"""
        # Mock database query to return empty list
        cost_service.db.query.return_value.filter.return_value.all.return_value = []
        
        # Get workflow cost
        cost_data = cost_service.get_workflow_cost("nonexistent_workflow")
        
        # Should return None
        assert cost_data is None
    
    def test_cost_analytics(self, cost_service):
        """Test cost analytics calculation"""
        # Mock database queries
        cost_service.db.query.return_value.scalar.side_effect = [5, 50.0]  # total_workflows, total_cost
        
        # Mock cost trend data
        mock_trend_data = [
            Mock(date="2024-03-27", total_cost=10.0),
            Mock(date="2024-03-26", total_cost=8.0)
        ]
        cost_service.db.query.return_value.group_by.return_value.order_by.return_value.limit.return_value.all.return_value = mock_trend_data
        
        # Mock top cost components
        mock_components = [
            Mock(component_name="gpu_provision", total_cost=20.0, usage_count=3),
            Mock(component_name="Dev Agent", total_cost=6.0, usage_count=2)
        ]
        cost_service.db.query.return_value.group_by.return_value.order_by.return_value.limit.return_value.all.return_value = mock_components
        
        # Get analytics
        analytics = cost_service.get_cost_analytics()
        
        # Verify analytics
        assert analytics["total_workflows"] == 5
        assert analytics["total_cost"] == 50.0
        assert analytics["average_cost_per_workflow"] == 10.0  # 50.0 / 5
        assert "cost_trend" in analytics
        assert "top_cost_components" in analytics
        assert "cost_efficiency_score" in analytics
        assert 0 <= analytics["cost_efficiency_score"] <= 100
    
    def test_cost_efficiency_scoring(self, cost_service):
        """Test cost efficiency scoring"""
        # Test high efficiency (low average cost)
        cost_service.db.query.return_value.scalar.side_effect = [10, 20.0]  # 10 workflows, 20 total cost
        analytics = cost_service.get_cost_analytics()
        expected_score = 100.0 - (2.0 * 10)  # 100 - (avg_cost * 10)
        assert analytics["cost_efficiency_score"] == expected_score
        
        # Test low efficiency (high average cost)
        cost_service.db.query.return_value.scalar.side_effect = [10, 100.0]  # 10 workflows, 100 total cost
        analytics = cost_service.get_cost_analytics()
        expected_score = 100.0 - (10.0 * 10)  # 100 - (avg_cost * 10)
        assert analytics["cost_efficiency_score"] == expected_score
