# VivanAI Testing Guide

This document provides comprehensive testing instructions for the VivanAI autonomous agent platform.

## 🧪 Test Suite Overview

The VivanAI platform includes a comprehensive test suite covering:

- **Unit Tests**: Individual component testing
- **Integration Tests**: Component interaction testing  
- **API Tests**: Endpoint functionality testing
- **Workflow Tests**: End-to-end workflow execution

## 📁 Test Structure

```
tests/
├── __init__.py              # Test package initialization
├── conftest.py              # Pytest configuration and fixtures
├── test_models.py           # Database model tests
├── test_tools.py            # Agent tool tests
├── test_state_management.py # Task state management tests
├── test_memory_service.py   # Memory service tests
├── test_approval_service.py # Approval service tests
├── test_workflow_integration.py # Workflow integration tests
└── test_api.py              # API endpoint tests
```

## 🚀 Running Tests

### Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run all tests
python run_tests.py

# Or run with pytest directly
pytest tests/ -v
```

### Individual Test Categories

```bash
# Database models
pytest tests/test_models.py -v

# Agent tools
pytest tests/test_tools.py -v

# State management
pytest tests/test_state_management.py -v

# Memory service
pytest tests/test_memory_service.py -v

# Approval service
pytest tests/test_approval_service.py -v

# Workflow integration
pytest tests/test_workflow_integration.py -v

# API endpoints
pytest tests/test_api.py -v
```

### Test Options

```bash
# Run with detailed output
pytest tests/ -v -s

# Run only specific test markers
pytest tests/ -m "unit" -v
pytest tests/ -m "integration" -v

# Stop on first failure
pytest tests/ -x -v

# Run with coverage (if coverage is installed)
pytest tests/ --cov=viva_ai --cov-report=html
```

## 🧪 Test Categories

### 1. Database Models Tests (`test_models.py`)

**Coverage:**
- Task model creation and relationships
- AgentLog model with workflow tracing
- Approval model with role validation
- WorkflowMemory model with expiration

**Key Tests:**
- Task creation with dependencies
- Model relationships (tasks ↔ logs ↔ approvals)
- Memory expiration handling
- Approval state transitions

### 2. Agent Tools Tests (`test_tools.py`)

**Coverage:**
- PO Analysis Tool functionality
- Code Generation Tool capabilities
- QA Testing Tool validation
- Tool registration and execution

**Key Tests:**
- Tool input/output validation
- Calculator code generation
- QA test execution and reporting
- Complete tool workflow integration

### 3. State Management Tests (`test_state_management.py`)

**Coverage:**
- Task state transitions
- DAG dependency resolution
- Workflow completion detection
- Failed task recovery

**Key Tests:**
- Valid/invalid state transitions
- Dependency-based task scheduling
- Workflow status monitoring
- Task reset functionality

### 4. Memory Service Tests (`test_memory_service.py`)

**Coverage:**
- Memory storage and retrieval
- Expiration handling
- Agent-based memory filtering
- Workflow memory cleanup

**Key Tests:**
- Memory CRUD operations
- Expiration logic
- Agent memory isolation
- Memory summary statistics

### 5. Approval Service Tests (`test_approval_service.py`)

**Coverage:**
- Approval request creation
- Tool approval validation
- Role-based approval logic
- Workflow approval isolation

**Key Tests:**
- Approval state management
- Tool approval auto-approval
- Multi-tool approval handling
- Workflow isolation

### 6. Workflow Integration Tests (`test_workflow_integration.py`)

**Coverage:**
- End-to-end workflow execution
- DAG-based task scheduling
- Memory integration
- Approval integration
- Error handling and recovery

**Key Tests:**
- Complete workflow execution
- Task dependency validation
- Memory persistence across steps
- Concurrent workflow execution
- Error handling scenarios

### 7. API Tests (`test_api.py`)

**Coverage:**
- All API endpoints
- Request/response validation
- Error handling
- CORS configuration
- Performance testing

**Key Tests:**
- Workflow execution endpoint
- Status monitoring endpoints
- Log retrieval endpoints
- Concurrent request handling
- Response format validation

## 🔧 Test Configuration

### Pytest Configuration (`pytest.ini`)

```ini
[tool:pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = -v --tb=short --strict-markers --disable-warnings --color=yes
markers = slow: marks tests as slow
         integration: marks tests as integration tests
         unit: marks tests as unit tests
         asyncio: marks tests as async
```

### Test Fixtures (`conftest.py`)

Key fixtures provided:
- `db_session`: In-memory SQLite database for each test
- `sample_workflow_data`: Sample workflow request data
- `sample_task_data`: Sample task creation data
- `sample_memory_data`: Sample memory storage data

## 📊 Test Coverage Areas

### ✅ Core Functionality
- [x] Database models and relationships
- [x] Agent tool execution
- [x] State management and DAG execution
- [x] Memory service operations
- [x] Approval system validation
- [x] Workflow orchestration
- [x] API endpoint functionality

### ✅ Integration Points
- [x] Agent ↔ Tool integration
- [x] Memory ↔ Workflow integration
- [x] Approval ↔ Tool integration
- [x] State ↔ Task integration
- [x] API ↔ Workflow integration

### ✅ Error Scenarios
- [x] Invalid input handling
- [x] Missing dependencies
- [x] Approval failures
- [x] Memory expiration
- [x] State transition errors

## 🚨 Test Best Practices

### 1. Test Isolation
- Each test uses a fresh database session
- Tests are independent and order-agnostic
- No shared state between tests

### 2. Comprehensive Coverage
- Test both success and failure scenarios
- Validate edge cases and boundary conditions
- Test error handling and recovery

### 3. Realistic Data
- Use realistic test data that mirrors production
- Test with various input sizes and complexities
- Include performance considerations

### 4. Async Testing
- Properly handle async/await in tests
- Use pytest-asyncio for async test functions
- Test concurrent execution scenarios

## 🔍 Test Results Interpretation

### Success Indicators
- ✅ All tests pass without errors
- ✅ Workflow execution completes successfully
- ✅ Memory and approval systems function correctly
- ✅ API endpoints respond properly

### Failure Analysis
- ❌ Check test output for specific error messages
- ❌ Verify database schema and model relationships
- ❌ Ensure all dependencies are properly installed
- ❌ Check for async/await syntax errors

## 🐛 Common Issues

### 1. Import Errors
```bash
# Ensure you're in the project directory
cd /path/to/viva-ai
python -m pytest tests/ -v
```

### 2. Database Issues
```bash
# Clean test database
rm -f test.db  # If using file-based SQLite
python -m pytest tests/ -v
```

### 3. Async Test Issues
```bash
# Ensure pytest-asyncio is installed
pip install pytest-asyncio
python -m pytest tests/ -v
```

## 📈 Performance Testing

The test suite includes basic performance validation:

- Workflow execution time limits
- Concurrent request handling
- Memory usage monitoring
- API response time validation

## 🔄 Continuous Integration

For CI/CD pipelines:

```bash
# Run complete test suite
python run_tests.py

# Exit with proper code
echo $?
```

## 📝 Adding New Tests

When adding new functionality:

1. Create corresponding test file in `tests/`
2. Follow existing naming conventions (`test_*.py`)
3. Use appropriate fixtures from `conftest.py`
4. Include both success and failure scenarios
5. Test integration with existing components

## 🎯 Test Goals

The test suite ensures:

- **Reliability**: Components work as expected
- **Integration**: Systems interact correctly
- **Performance**: Acceptable execution times
- **Robustness**: Graceful error handling
- **Maintainability**: Easy to extend and modify

---

## 🚀 Quick Validation

To quickly validate the platform works:

```bash
# Run the test suite
python run_tests.py

# If all tests pass, the platform is ready!
# You can also start the API server:
python -m api.main

# And test with curl:
curl -X POST "http://localhost:8000/run-workflow" \
  -H "Content-Type: application/json" \
  -d '{"requirement": "Build a test function"}'
```

The comprehensive test suite validates that the VivanAI platform is production-ready and functioning correctly across all components.
