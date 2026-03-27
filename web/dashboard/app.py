import streamlit as st
import requests
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from typing import Dict, Any, List

# Configuration
API_BASE_URL = "http://localhost:8000"

class ChiefOfStaffDashboard:
    def __init__(self):
        self.setup_page_config()
    
    def setup_page_config(self):
        """Setup Streamlit page configuration"""
        st.set_page_config(
            page_title="VivanAI Chief of Staff Dashboard",
            page_icon="📊",
            layout="wide",
            initial_sidebar_state="expanded"
        )
    
    def get_all_workflows(self) -> List[Dict[str, Any]]:
        """Get all workflow executions from API"""
        try:
            response = requests.get(f"{API_BASE_URL}/logs")
            
            if response.status_code == 200:
                logs = response.json().get("logs", [])
                # Group logs by workflow_id
                workflows = {}
                for log in logs:
                    workflow_id = log.get("workflow_id", "unknown")
                    if workflow_id not in workflows:
                        workflows[workflow_id] = {
                            "workflow_id": workflow_id,
                            "logs": [],
                            "agents": set(),
                            "start_time": log.get("timestamp"),
                            "end_time": log.get("timestamp"),
                            "status": "RUNNING"
                        }
                    
                    workflows[workflow_id]["logs"].append(log)
                    workflows[workflow_id]["agents"].add(log.get("agent_name", "Unknown"))
                    
                    # Update time range
                    timestamp = log.get("timestamp")
                    if timestamp:
                        if timestamp < workflows[workflow_id]["start_time"]:
                            workflows[workflow_id]["start_time"] = timestamp
                        if timestamp > workflows[workflow_id]["end_time"]:
                            workflows[workflow_id]["end_time"] = timestamp
                
                # Determine final status
                for workflow_id, workflow in workflows.items():
                    failed_logs = [log for log in workflow["logs"] if log.get("status") == "FAILED"]
                    if failed_logs:
                        workflow["status"] = "FAILED"
                    else:
                        success_logs = [log for log in workflow["logs"] if log.get("status") == "SUCCESS"]
                        if len(success_logs) >= 4:  # PO, Dev, QA, LabOps
                            workflow["status"] = "COMPLETED"
                        else:
                            workflow["status"] = "IN_PROGRESS"
                    
                    workflow["agents"] = list(workflow["agents"])
                
                return list(workflows.values())
            else:
                st.error(f"Error fetching workflows: {response.status_code}")
                return []
                
        except requests.exceptions.RequestException as e:
            st.error(f"Error fetching workflows: {str(e)}")
            return []
    
    def render_kpi_metrics(self, workflows: List[Dict[str, Any]]):
        """Render KPI metrics section"""
        st.header("📊 Executive KPIs")
        
        if not workflows:
            st.info("No workflow data available")
            return
        
        # Calculate metrics
        total_workflows = len(workflows)
        completed_workflows = len([w for w in workflows if w["status"] == "COMPLETED"])
        failed_workflows = len([w for w in workflows if w["status"] == "FAILED"])
        in_progress_workflows = len([w for w in workflows if w["status"] == "IN_PROGRESS"])
        
        # Calculate average execution time
        execution_times = []
        for workflow in workflows:
            if workflow["start_time"] and workflow["end_time"]:
                try:
                    start = datetime.fromisoformat(workflow["start_time"].replace('Z', '+00:00'))
                    end = datetime.fromisoformat(workflow["end_time"].replace('Z', '+00:00'))
                    execution_time = (end - start).total_seconds()
                    execution_times.append(execution_time)
                except:
                    pass
        
        avg_execution_time = sum(execution_times) / len(execution_times) if execution_times else 0
        
        # Display metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "Total Workflows",
                total_workflows,
                delta=f"+{in_progress_workflows} active" if in_progress_workflows else None
            )
        
        with col2:
            st.metric(
                "Success Rate",
                f"{(completed_workflows / total_workflows * 100):.1f}%",
                delta=f"+{completed_workflows} completed" if completed_workflows else None
            )
        
        with col3:
            st.metric(
                "Failed Workflows",
                failed_workflows,
                delta=f"-{failed_workflows}" if failed_workflows else None,
                delta_color="inverse"
            )
        
        with col4:
            st.metric(
                "Avg Execution Time",
                f"{avg_execution_time:.1f}s",
                delta="Optimized" if avg_execution_time < 60 else "Needs optimization"
            )
    
    def render_workflow_status_chart(self, workflows: List[Dict[str, Any]]):
        """Render workflow status distribution chart"""
        st.subheader("📈 Workflow Status Distribution")
        
        if not workflows:
            st.info("No workflow data available")
            return
        
        # Count statuses
        status_counts = {}
        for workflow in workflows:
            status = workflow["status"]
            status_counts[status] = status_counts.get(status, 0) + 1
        
        # Create pie chart
        fig = px.pie(
            values=list(status_counts.values()),
            names=list(status_counts.keys()),
            title="Workflow Status Distribution",
            color_discrete_map={
                "COMPLETED": "#00CC96",
                "FAILED": "#FF6692",
                "IN_PROGRESS": "#FFA500"
            }
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def render_agent_performance(self, workflows: List[Dict[str, Any]]):
        """Render agent performance metrics"""
        st.subheader("🤖 Agent Performance Analysis")
        
        if not workflows:
            st.info("No workflow data available")
            return
        
        # Collect agent statistics
        agent_stats = {}
        
        for workflow in workflows:
            for log in workflow["logs"]:
                agent = log.get("agent_name", "Unknown")
                status = log.get("status", "Unknown")
                execution_time = log.get("duration", 0)
                
                if agent not in agent_stats:
                    agent_stats[agent] = {
                        "total_executions": 0,
                        "successful_executions": 0,
                        "failed_executions": 0,
                        "total_time": 0
                    }
                
                agent_stats[agent]["total_executions"] += 1
                agent_stats[agent]["total_time"] += execution_time
                
                if status == "SUCCESS":
                    agent_stats[agent]["successful_executions"] += 1
                elif status == "FAILED":
                    agent_stats[agent]["failed_executions"] += 1
        
        # Display agent metrics
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Agent Success Rates**")
            for agent, stats in agent_stats.items():
                if stats["total_executions"] > 0:
                    success_rate = (stats["successful_executions"] / stats["total_executions"]) * 100
                    st.progress(success_rate / 100, text=f"{agent}: {success_rate:.1f}%")
        
        with col2:
            st.write("**Average Execution Time**")
            for agent, stats in agent_stats.items():
                if stats["total_executions"] > 0:
                    avg_time = stats["total_time"] / stats["total_executions"]
                    st.metric(agent, f"{avg_time:.0f}ms")
    
    def render_workflow_timeline(self, workflows: List[Dict[str, Any]]):
        """Render workflow execution timeline"""
        st.subheader("⏰ Recent Workflow Timeline")
        
        if not workflows:
            st.info("No workflow data available")
            return
        
        # Sort workflows by start time (most recent first)
        recent_workflows = sorted(
            workflows, 
            key=lambda w: w.get("start_time", ""), 
            reverse=True
        )[:10]  # Show last 10 workflows
        
        for workflow in recent_workflows:
            workflow_id = workflow["workflow_id"]
            status = workflow["status"]
            agents = workflow["agents"]
            
            # Status indicator
            if status == "COMPLETED":
                status_icon = "✅"
                status_color = "green"
            elif status == "FAILED":
                status_icon = "❌"
                status_color = "red"
            else:
                status_icon = "⏳"
                status_color = "orange"
            
            # Expandable workflow details
            with st.expander(f"{status_icon} {workflow_id[:8]}... - {status}"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.write(f"**Status:** {status}")
                    st.write(f"**Agents:** {', '.join(agents)}")
                
                with col2:
                    if workflow["start_time"]:
                        st.write(f"**Started:** {workflow['start_time']}")
                    if workflow["end_time"]:
                        st.write(f"**Ended:** {workflow['end_time']}")
                
                with col3:
                    # Show step breakdown
                    agent_counts = {}
                    for agent in agents:
                        agent_counts[agent] = agent_counts.get(agent, 0) + 1
                    
                    for agent, count in agent_counts.items():
                        st.write(f"**{agent}:** {count} steps")
    
    def render_insights_and_recommendations(self, workflows: List[Dict[str, Any]]):
        """Render AI-powered insights and recommendations"""
        st.header("🧠 AI Insights & Recommendations")
        
        if not workflows:
            st.info("No workflow data available for analysis")
            return
        
        # Calculate insights
        total_workflows = len(workflows)
        completed_workflows = len([w for w in workflows if w["status"] == "COMPLETED"])
        failed_workflows = len([w for w in workflows if w["status"] == "FAILED"])
        
        insights = []
        recommendations = []
        
        # Success rate insight
        if total_workflows > 0:
            success_rate = (completed_workflows / total_workflows) * 100
            if success_rate >= 90:
                insights.append("🎉 Excellent success rate! System is performing optimally.")
            elif success_rate >= 75:
                insights.append("✅ Good success rate. System is performing well.")
            elif success_rate >= 50:
                insights.append("⚠️ Moderate success rate. Some optimization needed.")
            else:
                insights.append("🚨 Low success rate. Immediate attention required.")
        
        # Failure analysis
        if failed_workflows > 0:
            # Find common failure patterns
            failed_agents = {}
            for workflow in workflows:
                if workflow["status"] == "FAILED":
                    for log in workflow["logs"]:
                        if log.get("status") == "FAILED":
                            agent = log.get("agent_name", "Unknown")
                            failed_agents[agent] = failed_agents.get(agent, 0) + 1
            
            if failed_agents:
                most_failing_agent = max(failed_agents, key=failed_agents.get)
                recommendations.append(f"🔧 Focus on optimizing {most_failing_agent} performance")
        
        # Performance insights
        execution_times = []
        for workflow in workflows:
            if workflow["start_time"] and workflow["end_time"]:
                try:
                    start = datetime.fromisoformat(workflow["start_time"].replace('Z', '+00:00'))
                    end = datetime.fromisoformat(workflow["end_time"].replace('Z', '+00:00'))
                    execution_time = (end - start).total_seconds()
                    execution_times.append(execution_time)
                except:
                    pass
        
        if execution_times:
            avg_time = sum(execution_times) / len(execution_times)
            if avg_time > 120:  # 2 minutes
                recommendations.append("⚡ Consider workflow optimization to reduce execution time")
            elif avg_time < 30:
                insights.append("🚀 Excellent workflow performance!")
        
        # Display insights
        if insights:
            st.subheader("💡 Key Insights")
            for insight in insights:
                st.success(insight)
        
        # Display recommendations
        if recommendations:
            st.subheader("📋 Recommendations")
            for recommendation in recommendations:
                st.info(recommendation)
        else:
            st.success("✅ No immediate recommendations - system is performing well!")
    
    def render_cost_overview(self):
        """Render cost overview section"""
        st.header("💰 Cost Overview")
        
        try:
            # Get cost analytics
            response = requests.get(f"{API_BASE_URL}/cost/analytics")
            if response.status_code == 200:
                analytics = response.json()
            else:
                analytics = None
                st.error(f"Error fetching cost analytics: {response.status_code}")
        except Exception as e:
            analytics = None
            st.error(f"Error fetching cost analytics: {str(e)}")
        
        if not analytics:
            st.info("No cost data available")
            return
        
        # Display cost metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Workflows", analytics.get("total_workflows", 0))
        
        with col2:
            total_cost = analytics.get("total_cost", 0.0)
            st.metric("Total Cost", f"{total_cost:.2f} units")
        
        with col3:
            avg_cost = analytics.get("average_cost_per_workflow", 0.0)
            st.metric("Avg Cost/Workflow", f"{avg_cost:.2f} units")
        
        with col4:
            efficiency = analytics.get("cost_efficiency_score", 0.0)
            st.metric("Cost Efficiency", f"{efficiency:.1f}%")
        
        # Cost trend chart
        if "cost_trend" in analytics and analytics["cost_trend"]:
            st.subheader("📈 Cost Trend")
            
            import pandas as pd
            import plotly.express as px
            
            # Convert to DataFrame
            trend_data = analytics["cost_trend"]
            df = pd.DataFrame(trend_data)
            df['date'] = pd.to_datetime(df['date'])
            
            # Create trend chart
            fig = px.line(
                df, 
                x='date', 
                y='cost',
                title='Workflow Cost Trend',
                labels={'cost': 'Cost (units)', 'date': 'Date'}
            )
            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        
        # Top cost components
        if "top_cost_components" in analytics and analytics["top_cost_components"]:
            st.subheader("🏆 Top Cost Components")
            
            components = analytics["top_cost_components"]
            for component in components:
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.write(f"**{component['component']}**")
                with col2:
                    st.metric("Total Cost", f"{component['total_cost']:.2f}")
                with col3:
                    st.metric("Usage Count", component['usage_count'])
        
        # Cost efficiency insights
        efficiency_score = analytics.get("cost_efficiency_score", 0.0)
        if efficiency_score >= 80:
            st.success("🎉 Excellent cost efficiency!")
        elif efficiency_score >= 60:
            st.info("👍 Good cost efficiency")
        elif efficiency_score >= 40:
            st.warning("⚠️ Moderate cost efficiency - consider optimization")
        else:
            st.error("🚨 Poor cost efficiency - optimization needed")
    
    def render_workflow_cost_details(self):
        """Render workflow cost details section"""
        st.subheader("📊 Workflow Cost Details")
        
        # Get recent workflows with cost data
        try:
            # Get some sample workflow IDs (in real implementation, would get from API)
            sample_workflow_ids = ["sample-1", "sample-2", "sample-3"]  # Mock data
            
            selected_workflow = st.selectbox(
                "Select Workflow",
                options=sample_workflow_ids,
                key="workflow_cost_selector"
            )
            
            if selected_workflow:
                # Get cost details for selected workflow
                response = requests.get(f"{API_BASE_URL}/cost/{selected_workflow}")
                if response.status_code == 200:
                    cost_data = response.json()
                    self._display_workflow_cost_breakdown(cost_data)
                else:
                    st.error(f"Error fetching cost details: {response.status_code}")
                    
        except Exception as e:
            st.error(f"Error: {str(e)}")
    
    def _display_workflow_cost_breakdown(self, cost_data):
        """Display detailed cost breakdown for a workflow"""
        if not cost_data:
            st.info("No cost data available")
            return
        
        # Summary metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Cost", f"{cost_data.get('total_cost', 0.0):.2f} units")
        
        with col2:
            agent_cost = cost_data.get('agent_cost', 0.0)
            st.metric("Agent Cost", f"{agent_cost:.2f} units")
        
        with col3:
            infra_cost = cost_data.get('infrastructure_cost', 0.0)
            st.metric("Infrastructure Cost", f"{infra_cost:.2f} units")
        
        # Cost breakdown chart
        if "breakdown" in cost_data:
            breakdown = cost_data["breakdown"]
            components = breakdown.get("components", {})
            
            if components:
                st.subheader("💸 Cost Breakdown by Component")
                
                import plotly.express as px
                import pandas as pd
                
                # Create pie chart
                df = pd.DataFrame(list(components.items()), columns=['Component', 'Cost'])
                
                fig = px.pie(
                    df, 
                    values='Cost', 
                    names='Component',
                    title='Cost Distribution'
                )
                st.plotly_chart(fig, use_container_width=True)
        
        # Cost insights
        if "insights" in cost_data and cost_data["insights"]:
            st.subheader("🧠 Cost Insights")
            for insight in cost_data["insights"]:
                st.info(f"💡 {insight}")
        
        # Recommendations
        if "recommendations" in cost_data and cost_data["recommendations"]:
            st.subheader("📋 Cost Recommendations")
            for recommendation in cost_data["recommendations"]:
                st.success(f"✅ {recommendation}")
    
    def render_header(self):
        """Render header with organization and user context"""
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            st.title("📊 VivanAI Chief of Staff Dashboard")
        
        with col2:
            # Organization info (mock for now)
            st.info(f"🏢 Demo Organization")
        
        with col3:
            # User role info (mock for now)
            st.info(f"👤 Admin")
        
        st.markdown("---")
    
    def render(self):
        """Main render method"""
        # Render header with organization context
        self.render_header()
        
        # Fetch workflow data
        with st.spinner("Loading workflow data..."):
            workflows = self.get_all_workflows()
        
        if not workflows:
            st.error("❌ Unable to fetch workflow data. Please ensure the backend API is running.")
            st.info("📡 Make sure the VivanAI backend is running on http://localhost:8000")
            return
        
        # Render dashboard sections
        self.render_kpi_metrics(workflows)
        st.markdown("---")
        
        col1, col2 = st.columns(2)
        with col1:
            self.render_workflow_status_chart(workflows)
        
        with col2:
            self.render_agent_performance(workflows)
        
        st.markdown("---")
        self.render_workflow_timeline(workflows)
        st.markdown("---")
        self.render_insights_and_recommendations(workflows)
        st.markdown("---")
        self.render_cost_overview()
        st.markdown("---")
        self.render_workflow_cost_details()
        
        # Refresh button
        if st.button("🔄 Refresh Dashboard", key="refresh_dashboard"):
            st.rerun()

def main():
    """Main function"""
    dashboard = ChiefOfStaffDashboard()
    dashboard.render()

if __name__ == "__main__":
    main()
