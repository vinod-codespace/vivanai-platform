# VivanAI - Autonomous Agent Platform for SDLC & LabOps

A modular AI platform where agent teams execute Software Development Lifecycle (SDLC) workflows using a DAG-based orchestration model.

## 🏗️ Architecture

- **Modular**: Clean separation between agents, workflows, and core services
- **Secure**: Approval-based execution with audit logging
- **Observable**: Comprehensive logging and monitoring
- **Extensible**: Easy to add new agents and workflows

## 🚀 Features

### SDLC Workflow Engine
- **PO Agent**: Converts requirements to structured user stories
- **Dev Agent**: Generates Python code from user stories
- **QA Agent**: Performs automated testing and quality checks
- **Approval System**: Ensures proper validation before execution

### Core Components
- **Database Models**: Tasks, Agent Logs, and Approvals
- **Workflow Orchestration**: DAG-based execution using LangGraph
- **REST API**: FastAPI endpoints for workflow execution
- **Observability**: Complete audit trail of all agent actions

## 📁 Project Structure

```
viva-ai/
├── api/
│   └── main.py              # FastAPI application
├── agents/
│   ├── roles/
│   │   ├── base_agent.py    # Base agent class
│   │   ├── po_agent.py      # Product Owner agent
│   │   ├── dev_agent.py     # Development agent
│   │   └── qa_agent.py      # Quality Assurance agent
│   └── flows/
│       └── sdlc_workflow.py # SDLC workflow orchestration
├── core/
│   └── approvals/
│       └── approval_service.py # Approval management
├── db/
│   ├── models.py            # SQLAlchemy models
│   └── database.py          # Database configuration
├── requirements.txt         # Python dependencies
└── README.md               # This file
```

## 🛠️ Tech Stack

- **Backend**: FastAPI, SQLAlchemy, Pydantic
- **Database**: SQLite (development), PostgreSQL (production)
- **Workflow**: LangGraph for DAG orchestration
- **Security**: Approval-based access control
- **Observability**: Comprehensive logging and monitoring

## 📋 Prerequisites

- Python 3.8+
- pip or poetry

## 🚀 Getting Started

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Application

```bash
python -m api.main
```

The API will be available at `http://localhost:8000`

### 3. Access the Documentation

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

## 📡 API Endpoints

### POST /run-workflow
Execute the SDLC workflow with a requirement.

**Request:**
```json
{
  "requirement": "Build a simple calculator function"
}
```

**Response:**
```json
{
  "success": true,
  "final_result": {
    "requirement": "...",
    "user_story": {...},
    "generated_code": {...},
    "qa_report": {...}
  },
  "execution_logs": [...]
}
```

### GET /logs
Retrieve execution logs for monitoring and debugging.

### GET /health
Health check endpoint.

## 🔄 Workflow Execution

The SDLC workflow follows this sequence:

1. **PO Agent**: Analyzes requirements and creates user stories
2. **Approval Check**: Validates and approves the user story
3. **Dev Agent**: Generates code based on user stories
4. **QA Agent**: Tests and validates the generated code

Each step is logged with:
- Timestamp
- Agent name
- Action performed
- Execution time
- Success/failure status
- Token cost (mock)

## 🔐 Security Features

- **Approval System**: All critical actions require approval
- **Audit Logging**: Complete audit trail of all activities
- **Data Masking**: Sensitive data is masked before processing
- **Access Control**: Role-based permissions (framework ready)

## 📊 Observability

- **Execution Logs**: Detailed logs for every agent action
- **Performance Metrics**: Execution time and token usage
- **Error Tracking**: Comprehensive error reporting
- **Workflow Status**: Real-time workflow execution status

## 🧪 Testing

```bash
# Run workflow with sample requirement
curl -X POST "http://localhost:8000/run-workflow" \
  -H "Content-Type: application/json" \
  -d '{"requirement": "Build a simple calculator function"}'

# Check execution logs
curl "http://localhost:8000/logs"
```

## 🔧 Configuration

### Database
- Development: SQLite (`./viva_ai.db`)
- Production: PostgreSQL (set `DATABASE_URL` environment variable)

### Environment Variables
```bash
DATABASE_URL=postgresql://user:pass@localhost/viva_ai
```

## 🚀 Development

### Adding New Agents

1. Create a new agent class inheriting from `BaseAgent`
2. Implement the `process` method
3. Add the agent to the workflow

```python
from agents.roles.base_agent import BaseAgent, AgentInput, AgentOutput

class CustomAgent(BaseAgent):
    def __init__(self):
        super().__init__("Custom Agent")
    
    async def process(self, input_data: AgentInput) -> AgentOutput:
        # Implement your logic here
        return AgentOutput(success=True, data={})
```

### Adding New Workflows

1. Create a new workflow class
2. Define the agent sequence
3. Add the API endpoint

## 📈 Roadmap

- [ ] Multi-agent collaboration
- [ ] External API integrations
- [ ] Advanced approval workflows
- [ ] Real-time monitoring dashboard
- [ ] Agent performance analytics
- [ ] Custom agent marketplace

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.

## 🆘 Support

For issues and questions:
- Create an issue on GitHub
- Check the API documentation at `/docs`
- Review the execution logs at `/logs`
