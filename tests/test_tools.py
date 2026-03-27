import pytest
from unittest.mock import Mock, AsyncMock
from tools.base_tool import BaseTool, ToolInput, ToolOutput, tool_registry
from tools.agent_tools import POAnalysisTool, CodeGenerationTool, QATestingTool

class TestBaseTool:
    """Test BaseTool functionality"""
    
    def test_tool_registration(self):
        """Test tool registration in registry"""
        initial_count = len(tool_registry.list_tools())
        
        # Create a test tool
        class TestTool(BaseTool):
            async def execute(self, input_data: ToolInput) -> ToolOutput:
                return ToolOutput(success=True, data={"test": "result"})
        
        tool = TestTool("test_tool", "Test tool description")
        
        # Check if registered
        assert len(tool_registry.list_tools()) == initial_count + 1
        assert tool_registry.get_tool("test_tool") == tool
    
    def test_tool_input_validation(self):
        """Test ToolInput model validation"""
        # Valid input
        input_data = ToolInput(
            data={"test": "data"},
            workflow_id="test-workflow",
            task_id=1,
            agent_name="Test Agent"
        )
        assert input_data.data == {"test": "data"}
        assert input_data.workflow_id == "test-workflow"
        assert input_data.task_id == 1
        assert input_data.agent_name == "Test Agent"
    
    def test_tool_output_validation(self):
        """Test ToolOutput model validation"""
        # Successful output
        output = ToolOutput(
            success=True,
            data={"result": "success"},
            execution_time=100.5
        )
        assert output.success is True
        assert output.data == {"result": "success"}
        assert output.execution_time == 100.5
        assert output.error is None
        
        # Failed output
        failed_output = ToolOutput(
            success=False,
            data={},
            error="Test error"
        )
        assert failed_output.success is False
        assert failed_output.error == "Test error"

class TestPOAnalysisTool:
    """Test PO Analysis Tool"""
    
    @pytest.fixture
    def po_tool(self):
        return POAnalysisTool()
    
    @pytest.mark.asyncio
    async def test_po_analysis_success(self, po_tool):
        """Test successful PO analysis"""
        input_data = ToolInput(data={"requirement": "Build a calculator"})
        
        result = await po_tool.execute(input_data)
        
        assert result.success is True
        assert "user_story" in result.data
        assert result.data["user_story"]["requirements"] == "Build a calculator"
        assert "title" in result.data["user_story"]
        assert "description" in result.data["user_story"]
        assert "acceptance_criteria" in result.data["user_story"]
    
    @pytest.mark.asyncio
    async def test_po_analysis_no_requirement(self, po_tool):
        """Test PO analysis with no requirement"""
        input_data = ToolInput(data={})
        
        result = await po_tool.execute(input_data)
        
        assert result.success is False
        assert "No requirement provided" in result.error
        assert result.data == {}

class TestCodeGenerationTool:
    """Test Code Generation Tool"""
    
    @pytest.fixture
    def code_tool(self):
        return CodeGenerationTool()
    
    @pytest.mark.asyncio
    async def test_code_generation_success(self, code_tool):
        """Test successful code generation"""
        user_story = {
            "requirements": "Build a calculator",
            "description": "Test description"
        }
        input_data = ToolInput(data={"user_story": user_story})
        
        result = await code_tool.execute(input_data)
        
        assert result.success is True
        assert "generated_code" in result.data
        assert result.data["generated_code"]["language"] == "python"
        assert "function_name" in result.data["generated_code"]
        assert "code" in result.data["generated_code"]
        assert "test_cases" in result.data["generated_code"]
    
    @pytest.mark.asyncio
    async def test_code_generation_calculator(self, code_tool):
        """Test code generation for calculator requirement"""
        user_story = {
            "requirements": "Build a simple calculator function",
            "description": "Test description"
        }
        input_data = ToolInput(data={"user_story": user_story})
        
        result = await code_tool.execute(input_data)
        
        assert result.success is True
        code = result.data["generated_code"]["code"]
        assert "def calculator(" in code
        assert "add" in code
        assert "subtract" in code
        assert "multiply" in code
        assert "divide" in code
    
    @pytest.mark.asyncio
    async def test_code_generation_no_user_story(self, code_tool):
        """Test code generation with no user story"""
        input_data = ToolInput(data={})
        
        result = await code_tool.execute(input_data)
        
        assert result.success is False
        assert "No user story provided" in result.error

class TestQATestingTool:
    """Test QA Testing Tool"""
    
    @pytest.fixture
    def qa_tool(self):
        return QATestingTool()
    
    @pytest.mark.asyncio
    async def test_qa_testing_success(self, qa_tool):
        """Test successful QA testing"""
        generated_code = {
            "function_name": "test_function",
            "code": "def test_function(): pass",
            "test_cases": [
                {"input": {"a": 1}, "expected": 2}
            ]
        }
        input_data = ToolInput(data={"generated_code": generated_code})
        
        result = await qa_tool.execute(input_data)
        
        assert result.success is True
        assert "qa_report" in result.data
        assert "test_results" in result.data["qa_report"]
        assert "code_quality" in result.data["qa_report"]
        assert "security_check" in result.data["qa_report"]
        assert "overall_status" in result.data["qa_report"]
        assert "recommendations" in result.data["qa_report"]
    
    @pytest.mark.asyncio
    async def test_qa_testing_no_code(self, qa_tool):
        """Test QA testing with no generated code"""
        input_data = ToolInput(data={})
        
        result = await qa_tool.execute(input_data)
        
        assert result.success is False
        assert "No generated code provided" in result.error
    
    @pytest.mark.asyncio
    async def test_qa_testing_calculator(self, qa_tool):
        """Test QA testing for calculator code"""
        generated_code = {
            "function_name": "calculator",
            "code": "def calculator(a, b, operation): return a + b",
            "test_cases": [
                {"input": {"a": 5, "b": 3, "operation": "add"}, "expected": 8},
                {"input": {"a": 10, "b": 2, "operation": "multiply"}, "expected": 20}
            ]
        }
        input_data = ToolInput(data={"generated_code": generated_code})
        
        result = await qa_tool.execute(input_data)
        
        assert result.success is True
        test_results = result.data["qa_report"]["test_results"]
        assert test_results["total"] == 2
        assert test_results["passed"] == 2
        assert test_results["failed"] == 0
        assert result.data["qa_report"]["overall_status"] == "PASS"

class TestToolIntegration:
    """Test tool integration and workflow"""
    
    @pytest.mark.asyncio
    async def test_complete_tool_workflow(self):
        """Test complete workflow through all tools"""
        # PO Analysis
        po_tool = POAnalysisTool()
        po_input = ToolInput(data={"requirement": "Build a calculator"})
        po_result = await po_tool.execute(po_input)
        
        assert po_result.success is True
        
        # Code Generation
        code_tool = CodeGenerationTool()
        code_input = ToolInput(data=po_result.data)
        code_result = await code_tool.execute(code_input)
        
        assert code_result.success is True
        
        # QA Testing
        qa_tool = QATestingTool()
        qa_input = ToolInput(data=code_result.data)
        qa_result = await qa_tool.execute(qa_input)
        
        assert qa_result.success is True
        assert qa_result.data["qa_report"]["overall_status"] == "PASS"
