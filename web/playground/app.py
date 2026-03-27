import streamlit as st
import requests
import json
import time
from datetime import datetime
from typing import Dict, Any, List

# Configuration
API_BASE_URL = "http://localhost:8000"

class WorkflowUI:
    def __init__(self):
        self.setup_page_config()
    
    def setup_page_config(self):
        """Setup Streamlit page configuration"""
        st.set_page_config(
            page_title="VivanAI Playground",
            page_icon="🤖",
            layout="wide",
            initial_sidebar_state="expanded"
        )
    
    def run_workflow(self, requirement: str) -> Dict[str, Any]:
        """Call API to run workflow"""
        try:
            response = requests.post(
                f"{API_BASE_URL}/run-workflow",
                json={"requirement": requirement},
                headers={"Content-Type": "application/json"},
                timeout=300  # 5 minutes timeout
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                st.error(f"API Error: {response.status_code} - {response.text}")
                return {"error": response.text}
                
        except requests.exceptions.RequestException as e:
            st.error(f"Connection Error: {str(e)}")
            return {"error": str(e)}
    
    def get_workflow_logs(self, workflow_id: str) -> List[Dict[str, Any]]:
        """Get workflow logs from API"""
        try:
            response = requests.get(f"{API_BASE_URL}/workflow/{workflow_id}/logs")
            
            if response.status_code == 200:
                return response.json().get("logs", [])
            else:
                st.error(f"Error fetching logs: {response.status_code}")
                return []
                
        except requests.exceptions.RequestException as e:
            st.error(f"Error fetching logs: {str(e)}")
            return []
    
    def approve_workflow(self, workflow_id: str, action: str, status: str) -> bool:
        """Approve workflow action"""
        try:
            # Note: This would need to be implemented in the backend
            # For now, we'll simulate the approval
            payload = {
                "workflow_id": workflow_id,
                "action": action,
                "status": status
            }
            
            # Simulate API call (would be POST /approve in real implementation)
            st.success(f"Approved {action} for workflow {workflow_id}")
            return True
            
        except Exception as e:
            st.error(f"Approval error: {str(e)}")
            return False
    
    def render_requirement_input(self):
        """Render requirement input section"""
        st.header("🚀 Workflow Trigger")
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            requirement = st.text_area(
                "Enter your requirement:",
                placeholder="e.g., Build a calculator function with basic operations",
                height=100,
                key="requirement_input"
            )
        
        with col2:
            st.write("")  # Spacer
            st.write("")  # Spacer
            if st.button("🎯 Run Workflow", type="primary", use_container_width=True):
                if requirement.strip():
                    with st.spinner("Executing workflow..."):
                        result = self.run_workflow(requirement.strip())
                        
                        if "error" not in result:
                            st.session_state.workflow_result = result
                            st.session_state.workflow_id = result.get("workflow_id")
                            st.success("✅ Workflow completed successfully!")
                        else:
                            st.session_state.workflow_result = None
                            st.session_state.workflow_id = None
                else:
                    st.error("Please enter a requirement")
    
    def render_execution_timeline(self):
        """Render execution timeline"""
        st.header("📊 Execution Timeline")
        
        if "workflow_result" not in st.session_state or not st.session_state.workflow_result:
            st.info("Run a workflow to see execution timeline")
            return
        
        result = st.session_state.workflow_result
        workflow_id = result.get("workflow_id")
        
        # Display workflow summary
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Workflow ID", workflow_id[:8] + "..." if workflow_id else "N/A")
        
        with col2:
            labops_data = result.get("labops", {})
            st.metric("Environment Status", labops_data.get("status", "Unknown"))
        
        with col3:
            logs_count = len(result.get("logs", []))
            st.metric("Steps Completed", logs_count)
        
        # Display execution steps
        logs = result.get("logs", [])
        
        if logs:
            st.subheader("Step-by-Step Execution")
            
            for i, log in enumerate(logs, 1):
                agent = log.get("agent", "Unknown")
                status = log.get("status", "Unknown")
                task_name = log.get("task_name", f"Step {i}")
                execution_time = log.get("execution_time", 0)
                
                # Status color
                if status == "SUCCESS":
                    status_color = "🟢"
                elif status == "FAILED":
                    status_color = "🔴"
                else:
                    status_color = "🟡"
                
                # Expandable section for each step
                with st.expander(f"{status_color} {task_name} - {agent}"):
                    col1, col2 = st.columns([2, 1])
                    
                    with col1:
                        st.write(f"**Agent:** {agent}")
                        st.write(f"**Status:** {status}")
                        if execution_time:
                            st.write(f"**Execution Time:** {execution_time:.2f}ms")
                    
                    with col2:
                        if status == "SUCCESS":
                            st.success("Completed")
                        elif status == "FAILED":
                            st.error("Failed")
                        else:
                            st.warning("In Progress")
                    
                    # Show additional details if available
                    if log.get("error"):
                        st.error(f"Error: {log['error']}")
        else:
            st.info("No execution logs available")
    
    def render_approval_panel(self):
        """Render approval panel"""
        st.header("🔐 Approval Panel")
        
        # Check if there are any pending approvals
        if "workflow_result" not in st.session_state or not st.session_state.workflow_result:
            st.info("No active workflow requiring approval")
            return
        
        # Mock approval check (in real implementation, would check API)
        workflow_id = st.session_state.workflow_id
        logs = st.session_state.workflow_result.get("logs", [])
        
        # Look for steps that might need approval (Dev and LabOps)
        approval_needed = []
        for log in logs:
            agent = log.get("agent", "")
            if agent in ["Dev Agent", "LabOps Agent"] and log.get("status") == "SUCCESS":
                approval_needed.append({
                    "agent": agent,
                    "task": log.get("task_name", ""),
                    "workflow_id": workflow_id
                })
        
        if approval_needed:
            st.warning("🔄 Approvals Required")
            
            for approval in approval_needed:
                st.subheader(f"Approval for: {approval['task']}")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    if st.button(f"✅ Approve {approval['agent']}", key=f"approve_{approval['agent']}"):
                        self.approve_workflow(
                            approval['workflow_id'],
                            approval['task'],
                            "APPROVED"
                        )
                
                with col2:
                    if st.button(f"❌ Reject {approval['agent']}", key=f"reject_{approval['agent']}"):
                        self.approve_workflow(
                            approval['workflow_id'],
                            approval['task'],
                            "REJECTED"
                        )
                
                with col3:
                    st.info(f"Agent: {approval['agent']}")
        else:
            st.success("✅ No approvals required")
    
    def render_chief_of_staff_summary(self):
        """Render Chief of Staff summary panel"""
        st.header("🧠 Chief of Staff Summary")
        
        if "workflow_result" not in st.session_state or not st.session_state.workflow_result:
            st.info("Run a workflow to see Chief of Staff summary")
            return
        
        result = st.session_state.workflow_result
        chief_summary = result.get("chief_of_staff_summary")
        
        if not chief_summary:
            st.info("Chief of Staff summary not available")
            return
        
        # Display summary
        summary_text = chief_summary.get("summary", "No summary available")
        status = chief_summary.get("status", "UNKNOWN")
        key_steps = chief_summary.get("key_steps", [])
        risks = chief_summary.get("risks", [])
        recommendations = chief_summary.get("recommendations", [])
        
        # Summary section
        st.subheader("📋 Summary")
        st.write(summary_text)
        
        # Status section
        col1, col2 = st.columns(2)
        with col1:
            st.write("**Status:**")
        with col2:
            if status == "SUCCESS":
                st.success("✅ SUCCESS")
            elif status == "FAILED":
                st.error("❌ FAILED")
            elif status == "PARTIAL":
                st.warning("⚠️ PARTIAL")
            else:
                st.info("❓ UNKNOWN")
        
        # Key steps section
        if key_steps:
            st.subheader("🎯 Key Steps")
            for step in key_steps:
                st.success(f"✅ {step}")
        
        # Risks section
        if risks:
            st.subheader("⚠️ Risks")
            for risk in risks:
                st.warning(f"⚠️ {risk}")
        else:
            st.subheader("⚠️ Risks")
            st.success("✅ No risks identified")
        
        # Recommendations section
        if recommendations:
            st.subheader("💡 Recommendations")
            for recommendation in recommendations:
                st.info(f"💡 {recommendation}")
        else:
            st.subheader("💡 Recommendations")
            st.info("ℹ️ No specific recommendations")
        
        # Cost information section
        if chief_summary.get("total_cost") is not None:
            st.subheader("💰 Cost Summary")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                total_cost = chief_summary.get("total_cost", 0.0)
                st.metric("Total Cost", f"{total_cost:.2f} units")
            
            with col2:
                cost_breakdown = chief_summary.get("cost_breakdown", {})
                agent_cost = cost_breakdown.get("agent_cost", 0.0)
                st.metric("Agent Cost", f"{agent_cost:.2f} units")
            
            with col3:
                infra_cost = cost_breakdown.get("infrastructure_cost", 0.0)
                st.metric("Infrastructure Cost", f"{infra_cost:.2f} units")
            
            # Cost insights
            cost_insights = chief_summary.get("cost_insights", [])
            if cost_insights:
                st.write("**Cost Insights:**")
                for insight in cost_insights:
                    st.info(f"💰 {insight}")
            
            # Cost breakdown details
            if cost_breakdown and "components" in cost_breakdown:
                components = cost_breakdown["components"]
                if components:
                    st.write("**Cost Breakdown:**")
                    for component, cost in components.items():
                        st.write(f"• {component}: {cost:.2f} units")
        else:
            st.subheader("💰 Cost Summary")
            st.info("💰 Cost data not available")
    
    def render_templates_section(self):
        """Render templates section"""
        st.header("📋 Templates")
        
        # Get templates from API
        try:
            response = requests.get(f"{API_BASE_URL}/templates")
            if response.status_code == 200:
                templates = response.json()
            else:
                templates = []
                st.error(f"Error fetching templates: {response.status_code}")
        except Exception as e:
            templates = []
            st.error(f"Error fetching templates: {str(e)}")
        
        if not templates:
            st.info("No templates available. Create templates from completed workflows.")
            return
        
        # Display templates
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.write(f"**Available Templates:** {len(templates)}")
        
        with col2:
            if st.button("🔄 Refresh Templates", key="refresh_templates"):
                st.rerun()
        
        # Template cards
        for template in templates:
            with st.expander(f"📄 {template['name']}"):
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.write(f"**ID:** `{template['id']}`")
                    st.write(f"**Description:** {template.get('description', 'No description')}")
                    st.write(f"**Created by:** {template['created_by']}")
                    st.write(f"**Created:** {template['created_at']}")
                    
                    if template.get('tags'):
                        tags = template['tags']
                        st.write("**Tags:**")
                        for tag in tags:
                            st.write(f"• {tag}")
                
                with col2:
                    # Template execution form
                    with st.form(f"template_form_{template['id']}"):
                        st.write("**Run Template:**")
                        
                        # Get template details for input schema
                        try:
                            template_response = requests.get(f"{API_BASE_URL}/templates/{template['id']}")
                            if template_response.status_code == 200:
                                template_details = template_response.json()
                                input_schema = template_details.get('input_schema', {})
                                properties = input_schema.get('properties', {})
                                
                                # Generate input fields based on schema
                                template_inputs = {}
                                for field_name, field_schema in properties.items():
                                    field_type = field_schema.get('type', 'string')
                                    field_description = field_schema.get('description', '')
                                    
                                    if field_type == 'string':
                                        template_inputs[field_name] = st.text_input(
                                            field_name if not field_description else f"{field_name} ({field_description})",
                                            key=f"input_{template['id']}_{field_name}"
                                        )
                                    elif field_type == 'number':
                                        template_inputs[field_name] = st.number_input(
                                            field_name if not field_description else f"{field_name} ({field_description})",
                                            key=f"input_{template['id']}_{field_name}"
                                        )
                                    elif field_type == 'boolean':
                                        template_inputs[field_name] = st.checkbox(
                                            field_name if not field_description else f"{field_name} ({field_description})",
                                            key=f"input_{template['id']}_{field_name}"
                                        )
                                    elif field_type == 'array':
                                        template_inputs[field_name] = st.text_area(
                                            field_name if not field_description else f"{field_name} ({field_description})",
                                            value="[]",
                                            key=f"input_{template['id']}_{field_name}"
                                        )
                                    elif field_type == 'object':
                                        template_inputs[field_name] = st.text_area(
                                            field_name if not field_description else f"{field_name} ({field_description})",
                                            value="{}",
                                            key=f"input_{template['id']}_{field_name}"
                                        )
                                
                                submitted = st.form_submit_button("🚀 Run Template", type="primary")
                                
                                if submitted:
                                    with st.spinner(f"Running template {template['name']}..."):
                                        # Execute template
                                        execution_request = {
                                            "template_id": template['id'],
                                            "inputs": template_inputs
                                        }
                                        
                                        try:
                                            exec_response = requests.post(
                                                f"{API_BASE_URL}/run-template",
                                                json=execution_request,
                                                headers={"Content-Type": "application/json"}
                                            )
                                            
                                            if exec_response.status_code == 200:
                                                exec_result = exec_response.json()
                                                st.success(f"✅ Template executed successfully!")
                                                st.json(exec_result)
                                            else:
                                                st.error(f"❌ Template execution failed: {exec_response.text}")
                                        except Exception as e:
                                            st.error(f"❌ Error executing template: {str(e)}")
                            else:
                                st.error("Could not load template details")
                        except Exception as e:
                            st.error(f"Error loading template details: {str(e)}")
                
                st.markdown("---")
    
    def render_save_template_option(self):
        """Render option to save current workflow as template"""
        if "workflow_result" not in st.session_state or not st.session_state.workflow_result:
            return
        
        workflow_result = st.session_state.workflow_result
        workflow_id = workflow_result.get("workflow_id")
        
        if not workflow_id:
            return
        
        st.subheader("💾 Save as Template")
        
        with st.expander("Save Current Workflow as Template"):
            with st.form("save_template_form"):
                template_name = st.text_input("Template Name*", key="template_name")
                template_description = st.text_area("Description", key="template_description")
                template_tags = st.text_input("Tags (comma-separated)", key="template_tags")
                
                submitted = st.form_submit_button("💾 Save as Template")
                
                if submitted:
                    if not template_name:
                        st.error("Template name is required")
                        return
                    
                    # Prepare template data
                    tags_list = [tag.strip() for tag in template_tags.split(",")] if template_tags else []
                    
                    template_data = {
                        "name": template_name,
                        "description": template_description,
                        "workflow_id": workflow_id,
                        "input_schema": {
                            "type": "object",
                            "properties": {
                                "requirement": {
                                    "type": "string",
                                    "description": "The requirement to process"
                                }
                            },
                            "required": ["requirement"]
                        },
                        "tags": tags_list,
                        "created_by": "playground_user"
                    }
                    
                    try:
                        with st.spinner("Saving template..."):
                            response = requests.post(
                                f"{API_BASE_URL}/save-workflow-as-template",
                                json=template_data,
                                headers={"Content-Type": "application/json"}
                            )
                            
                            if response.status_code == 200:
                                result = response.json()
                                st.success(f"✅ Template saved successfully! Template ID: {result['template_id']}")
                                # Clear the form
                                st.session_state.template_name = ""
                                st.session_state.template_description = ""
                                st.session_state.template_tags = ""
                            else:
                                st.error(f"❌ Failed to save template: {response.text}")
                    except Exception as e:
                        st.error(f"❌ Error saving template: {str(e)}")
    
    def render_legacy_chief_of_staff_summary(self):
        """Render the legacy Chief of Staff summary (for backward compatibility)"""
        st.header("🧠 Legacy Chief of Staff Summary")
        
        if "workflow_result" not in st.session_state or not st.session_state.workflow_result:
            st.info("Run a workflow to see Chief of Staff summary")
            return
        
        result = st.session_state.workflow_result
        logs = result.get("logs", [])
        labops_data = result.get("labops", {})
        
        # Workflow Summary
        st.subheader("📋 Workflow Summary")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.write("**Final Status:**")
            if labops_data.get("status") == "RUNNING":
                st.success("✅ Environment Running")
            elif labops_data.get("status") == "FAILED":
                st.error("❌ Environment Failed")
            else:
                st.warning("⏳ Environment Pending")
            
            st.write(f"**Environment ID:** {labops_data.get('environment_id', 'N/A')}")
        
        with col2:
            st.write("**Steps Completed:**")
            for log in logs:
                agent = log.get("agent", "Unknown")
                status = log.get("status", "Unknown")
                icon = "✅" if status == "SUCCESS" else "❌"
                st.write(f"{icon} {agent}")
        
        # Insights
        st.subheader("💡 Insights")
        
        insights = []
        risks = []
        
        for log in logs:
            agent = log.get("agent", "")
            status = log.get("status", "")
            
            if agent == "Dev Agent" and status == "SUCCESS":
                insights.append("Code generated successfully")
            elif agent == "QA Agent" and status == "SUCCESS":
                insights.append("Tests passed successfully")
            elif agent == "LabOps Agent" and status == "SUCCESS":
                insights.append("Environment provisioned successfully")
            elif agent == "LabOps Agent" and labops_data.get("status") == "RUNNING":
                insights.append("Infrastructure is operational")
            
            if status == "FAILED":
                risks.append(f"Failed step: {agent}")
        
        if insights:
            for insight in insights:
                st.success(f"✅ {insight}")
        
        # Risks
        if risks:
            st.subheader("⚠️ Risks")
            for risk in risks:
                st.error(f"🚨 {risk}")
        else:
            st.success("✅ No risks detected")
        
        # Key Metrics
        st.subheader("📈 Key Metrics")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Steps", len(logs))
        
        with col2:
            successful_steps = len([log for log in logs if log.get("status") == "SUCCESS"])
            st.metric("Successful", successful_steps)
        
        with col3:
            failed_steps = len([log for log in logs if log.get("status") == "FAILED"])
            st.metric("Failed", failed_steps)
        
        with col4:
            total_time = sum([log.get("execution_time", 0) for log in logs])
            st.metric("Total Time (ms)", f"{total_time:.0f}")
    
    def render_header(self):
        """Render header with organization and user context"""
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            st.title("🤖 VivanAI Playground")
        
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
        
        # Main layout
        self.render_requirement_input()
        st.markdown("---")
        
        if "workflow_result" in st.session_state and st.session_state.workflow_result:
            self.render_execution_timeline()
            st.markdown("---")
            
            self.render_approval_panel()
            st.markdown("---")
            
            self.render_chief_of_staff_summary()
            st.markdown("---")
            
            self.render_save_template_option()
            st.markdown("---")
            
            # Add option to show legacy summary
            with st.expander("📊 Show Legacy Summary"):
                self.render_legacy_chief_of_staff_summary()
        else:
            # Show welcome message
            st.info("👈 Enter a requirement and click 'Run Workflow' to get started")
            
            # Show sample workflows
            st.subheader("📝 Sample Workflows")
            sample_workflows = [
                "Build a calculator function with basic operations",
                "Create a user authentication system",
                "Implement a REST API for task management",
                "Build a data processing pipeline"
            ]
            
            for sample in sample_workflows:
                if st.button(f"🎯 Try: {sample}", key=f"sample_{len(sample)}"):
                    st.session_state.requirement_input = sample
                    st.rerun()
        
        # Always show templates section
        st.markdown("---")
        self.render_templates_section()

def main():
    """Main function"""
    app = WorkflowUI()
    app.render()

if __name__ == "__main__":
    main()
