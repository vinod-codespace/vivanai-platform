from typing import Dict, Any
from .base_tool import BaseTool, ToolInput, ToolOutput

class POAnalysisTool(BaseTool):
    """Tool for Product Owner analysis"""
    
    def __init__(self):
        super().__init__(
            name="po_analysis",
            description="Convert requirements into structured user stories",
            required_role="product_owner"
        )
    
    async def execute(self, input_data: ToolInput) -> ToolOutput:
        """Execute PO analysis"""
        try:
            requirement = input_data.data.get("requirement", "")
            
            if not requirement:
                return ToolOutput(
                    success=False,
                    data={},
                    error="No requirement provided"
                )
            
            # Mock user story generation
            user_story = {
                "title": f"User Story for {requirement[:50]}...",
                "description": f"As a user, I want {requirement.lower()} so that I can achieve my goals efficiently.",
                "acceptance_criteria": [
                    "Given the requirement is properly implemented",
                    "When I use the feature",
                    "Then it should work as expected"
                ],
                "priority": "medium",
                "story_points": 5,
                "requirements": requirement
            }
            
            return ToolOutput(
                success=True,
                data={
                    "user_story": user_story,
                    "processed_requirement": requirement
                }
            )
            
        except Exception as e:
            return ToolOutput(
                success=False,
                data={},
                error=f"PO analysis failed: {str(e)}"
            )

class CodeGenerationTool(BaseTool):
    """Tool for code generation"""
    
    def __init__(self):
        super().__init__(
            name="code_generation",
            description="Generate Python code from user stories",
            required_role="developer"
        )
    
    async def execute(self, input_data: ToolInput) -> ToolOutput:
        """Execute code generation"""
        try:
            user_story = input_data.data.get("user_story", {})
            requirements = user_story.get("requirements", "")
            
            if not user_story:
                return ToolOutput(
                    success=False,
                    data={},
                    error="No user story provided"
                )
            
            # Mock code generation
            code = self._generate_mock_code(requirements)
            
            generated_code = {
                "function_name": "generated_function",
                "code": code,
                "language": "python",
                "description": f"Generated function for: {requirements}",
                "dependencies": [],
                "test_cases": self._generate_test_cases(requirements)
            }
            
            return ToolOutput(
                success=True,
                data={
                    "generated_code": generated_code,
                    "user_story": user_story
                }
            )
            
        except Exception as e:
            return ToolOutput(
                success=False,
                data={},
                error=f"Code generation failed: {str(e)}"
            )
    
    def _generate_mock_code(self, requirements: str) -> str:
        """Generate mock Python code"""
        if "calculator" in requirements.lower():
            return '''
def calculator(a, b, operation):
    """Simple calculator function"""
    if operation == "add":
        return a + b
    elif operation == "subtract":
        return a - b
    elif operation == "multiply":
        return a * b
    elif operation == "divide":
        if b == 0:
            raise ValueError("Cannot divide by zero")
        return a / b
    else:
        raise ValueError(f"Unknown operation: {operation}")
'''
        else:
            return '''
def generated_function(input_data):
    """Generated function based on requirements"""
    result = process_input(input_data)
    return result

def process_input(data):
    """Process the input data"""
    return {"status": "success", "data": data}
'''
    
    def _generate_test_cases(self, requirements: str) -> list:
        """Generate mock test cases"""
        if "calculator" in requirements.lower():
            return [
                {"input": {"a": 5, "b": 3, "operation": "add"}, "expected": 8},
                {"input": {"a": 10, "b": 2, "operation": "multiply"}, "expected": 20},
                {"input": {"a": 10, "b": 2, "operation": "divide"}, "expected": 5}
            ]
        else:
            return [
                {"input": {"data": "test"}, "expected": {"status": "success", "data": "test"}}
            ]

class QATestingTool(BaseTool):
    """Tool for QA testing"""
    
    def __init__(self):
        super().__init__(
            name="qa_testing",
            description="Perform automated testing and quality checks",
            required_role="qa_engineer"
        )
    
    async def execute(self, input_data: ToolInput) -> ToolOutput:
        """Execute QA testing"""
        try:
            generated_code = input_data.data.get("generated_code", {})
            
            if not generated_code:
                return ToolOutput(
                    success=False,
                    data={},
                    error="No generated code provided"
                )
            
            # Mock test execution
            test_results = self._run_mock_tests(generated_code)
            
            qa_report = {
                "test_results": test_results,
                "code_quality": self._assess_code_quality(generated_code),
                "security_check": self._security_check(generated_code),
                "overall_status": "PASS" if test_results["passed"] == test_results["total"] else "FAIL",
                "recommendations": self._generate_recommendations(test_results)
            }
            
            return ToolOutput(
                success=True,
                data={
                    "qa_report": qa_report,
                    "generated_code": generated_code
                }
            )
            
        except Exception as e:
            return ToolOutput(
                success=False,
                data={},
                error=f"QA testing failed: {str(e)}"
            )
    
    def _run_mock_tests(self, generated_code: Dict[str, Any]) -> Dict[str, Any]:
        """Run mock tests"""
        test_cases = generated_code.get("test_cases", [])
        
        passed = 0
        failed = 0
        results = []
        
        for i, test_case in enumerate(test_cases):
            test_result = {
                "test_id": i + 1,
                "input": test_case["input"],
                "expected": test_case["expected"],
                "actual": test_case["expected"],  # Mock: assume tests pass
                "status": "PASS"
            }
            
            if test_result["status"] == "PASS":
                passed += 1
            else:
                failed += 1
            
            results.append(test_result)
        
        return {
            "total": len(test_cases),
            "passed": passed,
            "failed": failed,
            "results": results
        }
    
    def _assess_code_quality(self, generated_code: Dict[str, Any]) -> Dict[str, Any]:
        """Assess code quality"""
        return {
            "complexity": "low",
            "maintainability": "good",
            "documentation": "adequate",
            "style_score": 8.5,
            "issues": []
        }
    
    def _security_check(self, generated_code: Dict[str, Any]) -> Dict[str, Any]:
        """Perform security check"""
        code = generated_code.get("code", "")
        vulnerabilities = []
        
        if "eval(" in code:
            vulnerabilities.append("Use of eval() function")
        
        if "exec(" in code:
            vulnerabilities.append("Use of exec() function")
        
        return {
            "status": "SECURE" if not vulnerabilities else "WARNING",
            "vulnerabilities": vulnerabilities,
            "recommendations": ["Review code for security implications"] if vulnerabilities else []
        }
    
    def _generate_recommendations(self, test_results: Dict[str, Any]) -> list:
        """Generate recommendations"""
        recommendations = []
        
        if test_results["failed"] > 0:
            recommendations.append("Fix failing test cases")
        
        if test_results["total"] < 3:
            recommendations.append("Add more test cases for better coverage")
        
        if not recommendations:
            recommendations.append("All tests passed - code is ready for deployment")
        
        return recommendations
