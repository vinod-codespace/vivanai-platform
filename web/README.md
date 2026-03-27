# VivanAI Web Interface

This directory contains the web interfaces for the VivanAI platform, built with Streamlit for rapid MVP development.

## 📁 Structure

```
web/
├── playground/           # Interactive workflow playground
│   ├── app.py          # Main Streamlit application
│   └── requirements.txt # Python dependencies
├── dashboard/           # Chief of Staff analytics dashboard
│   ├── app.py          # Dashboard application
│   └── requirements.txt # Python dependencies
└── README.md           # This file
```

## 🚀 Quick Start

### Prerequisites

1. Ensure VivanAI backend is running on `http://localhost:8000`
2. Install Python dependencies
3. Run Streamlit applications

### Installation

```bash
# For Playground UI
cd web/playground
pip install -r requirements.txt

# For Dashboard
cd web/dashboard
pip install -r requirements.txt
```

### Running the Applications

#### Playground UI
```bash
cd web/playground
streamlit run app.py --server.port 8501
```

Access at: `http://localhost:8501`

#### Chief of Staff Dashboard
```bash
cd web/dashboard
streamlit run app.py --server.port 8502
```

Access at: `http://localhost:8502`

## 🎯 Features

### Playground UI (`/playground`)

1. **Workflow Trigger**
   - Text input for requirements
   - "Run Workflow" button
   - Direct API integration with backend

2. **Execution Timeline**
   - Step-by-step execution display
   - Agent status tracking
   - Expandable details for each step

3. **Approval Panel**
   - Approval buttons for Dev and LabOps agents
   - Status indicators
   - Mock approval workflow

4. **Chief of Staff Summary**
   - Workflow summary panel
   - Key insights and metrics
   - Risk assessment

### Dashboard (`/dashboard`)

1. **Executive KPIs**
   - Total workflows
   - Success rate
   - Failed workflows
   - Average execution time

2. **Workflow Analytics**
   - Status distribution charts
   - Agent performance metrics
   - Execution timeline

3. **AI Insights**
   - Performance analysis
   - Recommendations
   - Trend identification

## 🔌 API Integration

The web interfaces connect to the VivanAI backend API:

- `POST /run-workflow` - Execute workflows
- `GET /workflow/{workflow_id}/logs` - Fetch execution logs
- `GET /logs` - Get all workflow logs (dashboard)

## 🎨 UI Structure

### Playground Layout
```
┌─────────────────────────────────────┐
│ Requirement Input + Run Button        │
├─────────────────────────────────────┤
│ Execution Timeline                   │
├─────────────────────────────────────┤
│ Approval Panel (if needed)           │
├─────────────────────────────────────┤
│ Chief of Staff Summary               │
└─────────────────────────────────────┘
```

### Dashboard Layout
```
┌─────────────────────────────────────┐
│ Executive KPIs                       │
├─────────────────────────────────────┤
│ Status Chart    │ Agent Performance  │
├─────────────────────────────────────┤
│ Recent Workflow Timeline             │
├─────────────────────────────────────┤
│ AI Insights & Recommendations        │
└─────────────────────────────────────┘
```

## 🛠️ Technology Stack

- **Streamlit** - Rapid web app development
- **Requests** - HTTP client for API calls
- **Plotly** - Interactive charts (dashboard)
- **Pandas** - Data manipulation (dashboard)

## 🔧 Configuration

### API Endpoint Configuration

Update the `API_BASE_URL` in both applications if your backend runs on a different host/port:

```python
API_BASE_URL = "http://localhost:8000"  # Default
```

### Port Configuration

- Playground: `8501` (default)
- Dashboard: `8502` (default)

## 📱 Responsive Design

Both interfaces are designed to work on desktop and mobile devices with Streamlit's responsive layout system.

## 🔒 Security Notes

- No authentication implemented (MVP)
- Direct API calls to backend
- Consider adding authentication for production

## 🚀 Future Enhancements

1. **Authentication**: Add user login system
2. **Real-time Updates**: WebSocket integration
3. **Advanced Analytics**: More sophisticated metrics
4. **Custom Workflows**: Workflow template system
5. **Export Features**: PDF/CSV export functionality

## 🐛 Troubleshooting

### Common Issues

1. **Connection Errors**
   - Ensure backend is running on `localhost:8000`
   - Check firewall settings
   - Verify API endpoints are accessible

2. **Port Conflicts**
   - Change Streamlit port if already in use
   - Use `--server.port` flag

3. **Missing Dependencies**
   - Run `pip install -r requirements.txt`
   - Check Python version compatibility

### Debug Mode

Run Streamlit in debug mode for detailed error information:

```bash
streamlit run app.py --logger.level debug
```

## 📞 Support

For issues with the web interfaces:

1. Check backend API status first
2. Verify network connectivity
3. Review Streamlit logs for errors
4. Ensure all dependencies are installed

## 🎉 Success Criteria

✅ Users can trigger workflows from UI  
✅ Execution trace is visible and interactive  
✅ Approvals can be handled via UI  
✅ Chief of Staff summary provides insights  
✅ End-to-end workflow with backend integration  
✅ Responsive design works on multiple devices
