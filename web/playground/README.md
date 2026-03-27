# VivanAI Playground UI

Interactive web interface for triggering and monitoring VivanAI workflows.

## 🚀 Quick Start

```bash
cd web/playground
pip install -r requirements.txt
streamlit run app.py --server.port 8501
```

Access at: `http://localhost:8501`

## 🎯 Features

### 1. Workflow Trigger
- **Requirement Input**: Text area for entering workflow requirements
- **Run Button**: One-click workflow execution
- **Real-time Feedback**: Status updates during execution

### 2. Execution Timeline
- **Step-by-Step View**: Visual timeline of workflow execution
- **Agent Tracking**: Shows PO, Dev, QA, and LabOps agent progress
- **Expandable Details**: Click each step to see detailed information
- **Status Indicators**: ✅ Success, ❌ Failed, ⏳ In Progress

### 3. Approval Panel
- **Smart Detection**: Automatically detects when approvals are needed
- **One-Click Actions**: Approve/Reject buttons for each agent
- **Status Tracking**: Visual feedback on approval status

### 4. Chief of Staff Summary
- **Workflow Overview**: High-level summary of execution results
- **Key Insights**: AI-powered insights about the workflow
- **Risk Assessment**: Automatic identification of potential issues
- **Performance Metrics**: Execution time and success rates

## 🎨 UI Layout

```
┌─────────────────────────────────────┐
│ 🚀 Workflow Trigger                  │
│ [Requirement Input] [Run Workflow]   │
├─────────────────────────────────────┤
│ 📊 Execution Timeline                │
│ ✅ PO Analysis - PO Agent            │
│ ✅ Code Generation - Dev Agent        │
│ ✅ QA Testing - QA Agent              │
│ ✅ LabOps - LabOps Agent              │
├─────────────────────────────────────┤
│ 🔐 Approval Panel                     │
│ [Approve Dev] [Reject Dev]           │
│ [Approve LabOps] [Reject LabOps]      │
├─────────────────────────────────────┤
│ 🧠 Chief of Staff Summary             │
│ • Workflow Summary                    │
│ • Key Insights                        │
│ • Risk Assessment                     │
│ • Performance Metrics                 │
└─────────────────────────────────────┘
```

## 📝 Sample Workflows

The playground includes sample workflow templates:

1. **Calculator Function**: "Build a calculator function with basic operations"
2. **User Authentication**: "Create a user authentication system"
3. **REST API**: "Implement a REST API for task management"
4. **Data Pipeline**: "Build a data processing pipeline"

Click any sample to auto-fill the requirement input.

## 🔌 API Integration

The playground connects directly to the VivanAI backend:

- **POST /run-workflow**: Execute workflows with requirements
- **GET /workflow/{workflow_id}/logs**: Fetch execution logs
- **Response Parsing**: Extract and display workflow results

## 🎭 User Experience

### Workflow Execution Flow

1. **Input**: User enters requirement
2. **Execution**: Click "Run Workflow" button
3. **Monitoring**: Real-time execution timeline
4. **Approval**: Handle approvals if needed
5. **Summary**: Review Chief of Staff insights

### Visual Feedback

- **Loading States**: Spinners during API calls
- **Progress Indicators**: Step-by-step progress
- **Status Colors**: Green (success), Red (failed), Orange (pending)
- **Expandable Sections**: Click to reveal more details

## 🛠️ Technical Details

### Component Structure

```python
class WorkflowUI:
    - setup_page_config()
    - run_workflow(requirement)
    - get_workflow_logs(workflow_id)
    - approve_workflow(workflow_id, action, status)
    - render_requirement_input()
    - render_execution_timeline()
    - render_approval_panel()
    - render_chief_of_staff_summary()
```

### State Management

- **Session State**: Stores workflow results and IDs
- **Real-time Updates**: Automatic UI refresh on completion
- **Error Handling**: Graceful error display and recovery

### API Communication

- **Timeout Handling**: 5-minute timeout for workflow execution
- **Error Recovery**: Connection error handling
- **Response Parsing**: JSON response validation

## 🎯 Success Criteria

✅ **User can trigger workflow from UI** - One-click execution  
✅ **Execution trace is visible** - Detailed timeline view  
✅ **Approval can be given via UI** - Interactive approval panel  
✅ **Summary view explains what happened** - Chief of Staff insights  
✅ **Works end-to-end with backend** - Full API integration  

## 🚀 Getting Started Example

1. **Open Playground**: Navigate to `http://localhost:8501`
2. **Enter Requirement**: Type "Build a todo app with CRUD operations"
3. **Run Workflow**: Click the "Run Workflow" button
4. **Monitor Progress**: Watch the execution timeline update
5. **Handle Approvals**: Click approve buttons if prompted
6. **Review Summary**: Check the Chief of Staff insights

## 🔧 Customization

### API Configuration

Update the API endpoint if needed:

```python
API_BASE_URL = "http://localhost:8000"  # Change if backend runs elsewhere
```

### UI Customization

- **Colors**: Modify status indicators and themes
- **Layout**: Adjust column widths and sections
- **Features**: Add new panels or metrics

## 🐛 Troubleshooting

### Common Issues

1. **Backend Not Running**
   - Ensure VivanAI backend is running on port 8000
   - Check API connectivity

2. **Workflow Timeout**
   - Long workflows may timeout (5 minutes)
   - Monitor backend logs for issues

3. **Display Issues**
   - Refresh the page if UI doesn't update
   - Check browser console for errors

### Debug Mode

Run with debug logging:

```bash
streamlit run app.py --logger.level debug
```

## 🎉 MVP Complete

The Playground UI provides a complete user interface for the VivanAI platform with:

- **Intuitive Workflow Trigger**: Simple text input and execution
- **Real-time Monitoring**: Live execution timeline
- **Interactive Approvals**: One-click approval system
- **Executive Summary**: Chief of Staff insights panel
- **End-to-end Integration**: Full backend connectivity

The interface successfully bridges the gap between the powerful VivanAI backend and user-friendly interaction, making AI-powered workflows accessible to all users.
