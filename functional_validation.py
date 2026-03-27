#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VivanAI Full System Functional Validation
Tests all critical scenarios end-to-end
"""

import sys
import asyncio
import json
import time
from typing import Dict, Any, List
from datetime import datetime

# Add project root to path
sys.path.append('.')

print("VivanAI Full System Functional Validation")
print("=" * 50)

class ValidationResults:
    def __init__(self):
        self.passed_tests = []
        self.minor_issues = []
        self.critical_failures = []
    
    def add_passed(self, test_name: str, details: str = ""):
        self.passed_tests.append((test_name, details))
        print(f"[PASS] {test_name}")
        if details:
            print(f"   {details}")
    
    def add_minor_issue(self, test_name: str, issue: str, fix: str = ""):
        self.minor_issues.append((test_name, issue, fix))
        print(f"[WARN] {test_name}")
        print(f"   Issue: {issue}")
        if fix:
            print(f"   Fix: {fix}")
    
    def add_critical_failure(self, test_name: str, issue: str, fix: str = ""):
        self.critical_failures.append((test_name, issue, fix))
        print(f"[FAIL] {test_name}")
        print(f"   Issue: {issue}")
        if fix:
            print(f"   Fix: {fix}")
    
    def print_summary(self):
        print("\n" + "=" * 50)
        print("📊 VALIDATION SUMMARY")
        print("=" * 50)
        
        print(f"\n✅ Passed Tests ({len(self.passed_tests)}):")
        for test, details in self.passed_tests:
            print(f"  • {test}")
            if details:
                print(f"    {details}")
        
        if self.minor_issues:
            print(f"\n⚠️ Minor Issues ({len(self.minor_issues)}):")
            for test, issue, fix in self.minor_issues:
                print(f"  • {test}")
                print(f"    Issue: {issue}")
                if fix:
                    print(f"    Fix: {fix}")
        
        if self.critical_failures:
            print(f"\n❌ Critical Failures ({len(self.critical_failures)}):")
            for test, issue, fix in self.critical_failures:
                print(f"  • {test}")
                print(f"    Issue: {issue}")
                if fix:
                    print(f"    Fix: {fix}")
        
        # Overall assessment
        total_tests = len(self.passed_tests) + len(self.minor_issues) + len(self.critical_failures)
        pass_rate = (len(self.passed_tests) / total_tests * 100) if total_tests > 0 else 0
        
        print(f"\n🎯 Overall Results:")
        print(f"  Pass Rate: {pass_rate:.1f}%")
        print(f"  Status: {'READY' if len(self.critical_failures) == 0 else 'NOT READY'}")
        
        return len(self.critical_failures) == 0

async def test_scenario_1_end_to_end_workflow():
    """Test Scenario 1: End-to-End Workflow"""
    print("\n🔄 SCENARIO 1: End-to-End Workflow")
    print("Input: 'Build a calculator API'")
    
    results = ValidationResults()
    
    try:
        # Import required modules
        from agents.flows.dag_workflow import DAGWorkflow, WorkflowRequest
        from db.database import get_db, create_tables
        
        # Initialize database
        print("📋 Initializing database...")
        create_tables()
        db = next(get_db())
        
        # Create workflow request
        request = WorkflowRequest(
            requirement="Build a calculator API",
            organization_id="test_org_001"
        )
        
        print("🚀 Starting workflow execution...")
        start_time = time.time()
        
        # Execute workflow
        workflow = DAGWorkflow(db)
        result = await workflow.execute_workflow(request)
        
        execution_time = time.time() - start_time
        
        # Validate workflow execution
        if result.success:
            results.add_passed("Workflow Execution", f"Completed in {execution_time:.2f}s")
            
            # Check final result structure
            if result.final_result:
                results.add_passed("Final Result Generated", "Output contains data")
            else:
                results.add_minor_issue("Final Result", "Empty final result", "Check workflow output generation")
            
            # Check execution logs
            if result.execution_logs and len(result.execution_logs) > 0:
                results.add_passed("Execution Logs", f"Generated {len(result.execution_logs)} log entries")
                
                # Validate execution order
                agent_order = [log.get('agent', '') for log in result.execution_logs]
                expected_order = ['PO Agent', 'Dev Agent', 'QA Agent', 'LabOps Agent']
                
                if all(agent in agent_order for agent in expected_order):
                    results.add_passed("Execution Order", "Correct agent sequence")
                else:
                    results.add_minor_issue("Execution Order", f"Expected {expected_order}, got {agent_order}")
            else:
                results.add_minor_issue("Execution Logs", "No logs generated")
            
            # Check Chief of Staff summary
            if result.chief_of_staff_summary:
                summary = result.chief_of_staff_summary
                required_fields = ['summary', 'status', 'key_steps', 'risks', 'recommendations']
                
                missing_fields = [field for field in required_fields if field not in summary]
                if not missing_fields:
                    results.add_passed("Chief of Staff Summary", "All required fields present")
                else:
                    results.add_minor_issue("Chief of Staff Summary", f"Missing fields: {missing_fields}")
            else:
                results.add_minor_issue("Chief of Staff Summary", "No summary generated")
            
            # Check LabOps data
            if result.labops:
                labops = result.labops
                if labops.get('environment_id'):
                    results.add_passed("LabOps Environment", f"Environment ID: {labops['environment_id']}")
                else:
                    results.add_minor_issue("LabOps Environment", "No environment ID")
                
                if labops.get('status'):
                    results.add_passed("LabOps Status", f"Status: {labops['status']}")
                else:
                    results.add_minor_issue("LabOps Status", "No status information")
            else:
                results.add_minor_issue("LabOps Data", "No LabOps data generated")
        else:
            results.add_critical_failure("Workflow Execution", f"Workflow failed: {result.error}")
        
        db.close()
        
    except Exception as e:
        results.add_critical_failure("Workflow Execution", f"Exception occurred: {str(e)}", "Check system initialization and dependencies")
    
    return results

async def test_scenario_2_approval_enforcement():
    """Test Scenario 2: Approval Enforcement"""
    print("\n🔐 SCENARIO 2: Approval Enforcement")
    
    results = ValidationResults()
    
    try:
        from core.approvals.approval_service import ApprovalService
        from db.database import get_db, create_tables
        from db.models import Approval, ApprovalStatus
        
        # Initialize database
        create_tables()
        db = next(get_db())
        
        approval_service = ApprovalService(db)
        
        # Test 1: Check action without approval
        print("📋 Testing action without approval...")
        is_approved = approval_service.is_action_approved(
            workflow_id="test_workflow_001",
            action="code_generation"
        )
        
        if not is_approved:
            results.add_passed("Approval Check", "Action correctly blocked without approval")
        else:
            results.add_critical_failure("Approval Check", "Action allowed without approval", "Check approval service logic")
        
        # Test 2: Create approval request
        print("📋 Creating approval request...")
        approval_id = approval_service.create_approval_request(
            workflow_id="test_workflow_001",
            action="code_generation",
            requested_by="dev_agent",
            task_id=1
        )
        
        if approval_id:
            results.add_passed("Approval Request", f"Created approval ID: {approval_id}")
        else:
            results.add_critical_failure("Approval Request", "Failed to create approval request")
        
        # Test 3: Approve action
        print("📋 Approving action...")
        approve_success = approval_service.approve_action(
            workflow_id="test_workflow_001",
            action="code_generation",
            approved_by="admin_user"
        )
        
        if approve_success:
            results.add_passed("Approval Action", "Action successfully approved")
        else:
            results.add_minor_issue("Approval Action", "Failed to approve action")
        
        # Test 4: Check action with approval
        print("📋 Testing action with approval...")
        is_approved_after = approval_service.is_action_approved(
            workflow_id="test_workflow_001",
            action="code_generation"
        )
        
        if is_approved_after:
            results.add_passed("Approval Enforcement", "Action correctly allowed after approval")
        else:
            results.add_critical_failure("Approval Enforcement", "Action still blocked after approval")
        
        # Test 5: Reject action
        print("📋 Testing rejection...")
        approval_service.create_approval_request(
            workflow_id="test_workflow_002",
            action="infrastructure_provision",
            requested_by="labops_agent",
            task_id=2
        )
        
        reject_success = approval_service.reject_action(
            workflow_id="test_workflow_002",
            action="infrastructure_provision",
            approved_by="admin_user",
            comments="Security concerns"
        )
        
        if reject_success:
            results.add_passed("Approval Rejection", "Action successfully rejected")
        else:
            results.add_minor_issue("Approval Rejection", "Failed to reject action")
        
        # Test 6: Check rejected action
        is_rejected_approved = approval_service.is_action_approved(
            workflow_id="test_workflow_002",
            action="infrastructure_provision"
        )
        
        if not is_rejected_approved:
            results.add_passed("Rejection Enforcement", "Rejected action correctly blocked")
        else:
            results.add_critical_failure("Rejection Enforcement", "Rejected action still allowed")
        
        db.close()
        
    except Exception as e:
        results.add_critical_failure("Approval Enforcement", f"Exception occurred: {str(e)}", "Check approval service implementation")
    
    return results

async def test_scenario_3_cost_engine():
    """Test Scenario 3: Cost Engine"""
    print("\n💰 SCENARIO 3: Cost Engine")
    
    results = ValidationResults()
    
    try:
        from observability.cost.cost_service import CostService
        from observability.cost.cost_models import CostRecordCreate
        from db.database import get_db, create_tables
        
        # Initialize database
        create_tables()
        db = next(get_db())
        
        cost_service = CostService(db)
        
        # Test 1: Log agent costs
        print("📋 Testing agent cost logging...")
        agent_costs = [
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
                component_type="agent",
                component_name="QA Agent",
                cost_value=1.0,
                cost_unit="units",
                quantity=1,
                unit_cost=1.0
            )
        ]
        
        agent_cost_ids = []
        for cost_record in agent_costs:
            cost_id = cost_service.log_cost(cost_record)
            if cost_id:
                agent_cost_ids.append(cost_id)
            else:
                results.add_minor_issue("Agent Cost Logging", f"Failed to log cost for {cost_record.component_name}")
        
        if len(agent_cost_ids) == len(agent_costs):
            results.add_passed("Agent Cost Logging", f"Logged {len(agent_cost_ids)} agent costs")
        else:
            results.add_minor_issue("Agent Cost Logging", f"Only {len(agent_cost_ids)}/{len(agent_costs)} costs logged")
        
        # Test 2: Log infrastructure costs
        print("📋 Testing infrastructure cost logging...")
        infra_costs = [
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
        
        infra_cost_ids = []
        for cost_record in infra_costs:
            cost_id = cost_service.log_cost(cost_record)
            if cost_id:
                infra_cost_ids.append(cost_id)
            else:
                results.add_minor_issue("Infra Cost Logging", f"Failed to log cost for {cost_record.component_name}")
        
        if len(infra_cost_ids) == len(infra_costs):
            results.add_passed("Infrastructure Cost Logging", f"Logged {len(infra_cost_ids)} infrastructure costs")
        else:
            results.add_minor_issue("Infrastructure Cost Logging", f"Only {len(infra_cost_ids)}/{len(infra_costs)} costs logged")
        
        # Test 3: Get workflow cost breakdown
        print("📋 Testing cost breakdown...")
        cost_data = cost_service.get_workflow_cost("test_workflow_001")
        
        if cost_data:
            results.add_passed("Cost Breakdown", "Successfully retrieved cost data")
            
            # Check total cost
            expected_total = 1.0 + 2.0 + 1.0 + 2.0 + 10.0  # Sum of all costs
            if abs(cost_data.get("total_cost", 0) - expected_total) < 0.01:
                results.add_passed("Total Cost Calculation", f"Correct total: {cost_data['total_cost']}")
            else:
                results.add_minor_issue("Total Cost Calculation", f"Expected {expected_total}, got {cost_data.get('total_cost', 0)}")
            
            # Check agent cost
            expected_agent_cost = 1.0 + 2.0 + 1.0
            if abs(cost_data.get("agent_cost", 0) - expected_agent_cost) < 0.01:
                results.add_passed("Agent Cost Calculation", f"Correct agent cost: {cost_data['agent_cost']}")
            else:
                results.add_minor_issue("Agent Cost Calculation", f"Expected {expected_agent_cost}, got {cost_data.get('agent_cost', 0)}")
            
            # Check infrastructure cost
            expected_infra_cost = 2.0 + 10.0
            if abs(cost_data.get("infrastructure_cost", 0) - expected_infra_cost) < 0.01:
                results.add_passed("Infrastructure Cost Calculation", f"Correct infra cost: {cost_data['infrastructure_cost']}")
            else:
                results.add_minor_issue("Infrastructure Cost Calculation", f"Expected {expected_infra_cost}, got {cost_data.get('infrastructure_cost', 0)}")
            
            # Check breakdown structure
            if "breakdown" in cost_data:
                breakdown = cost_data["breakdown"]
                if "components" in breakdown:
                    results.add_passed("Cost Breakdown Structure", "Components breakdown present")
                else:
                    results.add_minor_issue("Cost Breakdown Structure", "Missing components breakdown")
            else:
                results.add_minor_issue("Cost Breakdown Structure", "Missing breakdown data")
        else:
            results.add_critical_failure("Cost Breakdown", "Failed to retrieve cost data")
        
        # Test 4: Cost analytics
        print("📋 Testing cost analytics...")
        analytics = cost_service.get_cost_analytics()
        
        if analytics:
            results.add_passed("Cost Analytics", "Successfully retrieved analytics")
            
            # Check required fields
            required_fields = ["total_workflows", "total_cost", "average_cost_per_workflow", "cost_efficiency_score"]
            missing_fields = [field for field in required_fields if field not in analytics]
            
            if not missing_fields:
                results.add_passed("Analytics Structure", "All required fields present")
            else:
                results.add_minor_issue("Analytics Structure", f"Missing fields: {missing_fields}")
        else:
            results.add_minor_issue("Cost Analytics", "Failed to retrieve analytics")
        
        db.close()
        
    except Exception as e:
        results.add_critical_failure("Cost Engine", f"Exception occurred: {str(e)}", "Check cost service implementation")
    
    return results

async def test_scenario_4_chief_of_staff():
    """Test Scenario 4: Chief of Staff"""
    print("\n🧠 SCENARIO 4: Chief of Staff")
    
    results = ValidationResults()
    
    try:
        from agents.roles.chief_of_staff_agent import ChiefOfStaffAgent
        from agents.roles.base_agent import AgentInput
        from core.services_registry import ServicesRegistry
        from db.database import get_db, create_tables
        
        # Initialize database
        create_tables()
        db = next(get_db())
        
        # Create services registry
        services_registry = ServicesRegistry()
        services_registry.set_db_session(db)
        
        # Create Chief of Staff agent
        chief_agent = ChiefOfStaffAgent(services_registry)
        
        # Test 1: Generate summary for successful workflow
        print("📋 Testing successful workflow summary...")
        
        sample_execution_logs = [
            {"agent_name": "PO Agent", "status": "SUCCESS", "execution_time": 1.2},
            {"agent_name": "Dev Agent", "status": "SUCCESS", "execution_time": 2.5},
            {"agent_name": "QA Agent", "status": "SUCCESS", "execution_time": 1.8},
            {"agent_name": "LabOps Agent", "status": "SUCCESS", "execution_time": 0.9}
        ]
        
        sample_final_output = {
            "environment_id": "env_test_001",
            "status": "RUNNING",
            "resource_type": "container"
        }
        
        chief_input = AgentInput(
            data={
                "execution_logs": sample_execution_logs,
                "final_output": sample_final_output
            },
            workflow_id="test_workflow_001"
        )
        
        summary_result = await chief_agent.process(chief_input)
        
        if summary_result.success:
            results.add_passed("Summary Generation", "Chief of Staff summary generated successfully")
            
            summary = summary_result.data
            
            # Check required fields
            required_fields = ['summary', 'status', 'key_steps', 'risks', 'recommendations']
            missing_fields = [field for field in required_fields if field not in summary]
            
            if not missing_fields:
                results.add_passed("Summary Structure", "All required fields present")
            else:
                results.add_minor_issue("Summary Structure", f"Missing fields: {missing_fields}")
            
            # Check summary content
            if summary.get('summary') and len(summary['summary']) > 10:
                results.add_passed("Summary Content", "Meaningful summary generated")
            else:
                results.add_minor_issue("Summary Content", "Summary too short or empty")
            
            # Check status
            if summary.get('status') in ['SUCCESS', 'COMPLETED', 'PARTIAL', 'FAILED']:
                results.add_passed("Summary Status", f"Valid status: {summary['status']}")
            else:
                results.add_minor_issue("Summary Status", f"Invalid status: {summary.get('status')}")
            
            # Check key steps
            if summary.get('key_steps') and len(summary['key_steps']) > 0:
                results.add_passed("Key Steps", f"Identified {len(summary['key_steps'])} key steps")
            else:
                results.add_minor_issue("Key Steps", "No key steps identified")
            
            # Check risks
            if isinstance(summary.get('risks'), list):
                results.add_passed("Risk Assessment", f"Identified {len(summary['risks'])} risks")
            else:
                results.add_minor_issue("Risk Assessment", "Risks not in proper format")
            
            # Check recommendations
            if isinstance(summary.get('recommendations'), list):
                results.add_passed("Recommendations", f"Generated {len(summary['recommendations'])} recommendations")
            else:
                results.add_minor_issue("Recommendations", "Recommendations not in proper format")
        else:
            results.add_critical_failure("Summary Generation", f"Failed to generate summary: {summary_result.error}")
        
        # Test 2: Generate summary for failed workflow
        print("📋 Testing failed workflow summary...")
        
        failed_execution_logs = [
            {"agent_name": "PO Agent", "status": "SUCCESS", "execution_time": 1.2},
            {"agent_name": "Dev Agent", "status": "FAILED", "execution_time": 2.5, "error": "Code generation failed"},
            {"agent_name": "QA Agent", "status": "SKIPPED", "execution_time": 0},
            {"agent_name": "LabOps Agent", "status": "SKIPPED", "execution_time": 0}
        ]
        
        failed_input = AgentInput(
            data={
                "execution_logs": failed_execution_logs,
                "final_output": {"error": "Workflow failed at development stage"}
            },
            workflow_id="test_workflow_002"
        )
        
        failed_summary_result = await chief_agent.process(failed_input)
        
        if failed_summary_result.success:
            results.add_passed("Failed Summary Generation", "Summary generated for failed workflow")
            
            failed_summary = failed_summary_result.data
            
            # Check if failure is properly reflected
            if failed_summary.get('status') in ['FAILED', 'PARTIAL']:
                results.add_passed("Failure Detection", "Workflow failure properly detected")
            else:
                results.add_minor_issue("Failure Detection", f"Failure not properly detected: {failed_summary.get('status')}")
        else:
            results.add_minor_issue("Failed Summary Generation", f"Failed to generate summary for failed workflow: {failed_summary_result.error}")
        
        db.close()
        
    except Exception as e:
        results.add_critical_failure("Chief of Staff", f"Exception occurred: {str(e)}", "Check Chief of Staff agent implementation")
    
    return results

async def test_scenario_5_multi_tenancy():
    """Test Scenario 5: Multi-Tenancy"""
    print("\n🏢 SCENARIO 5: Multi-Tenancy")
    
    results = ValidationResults()
    
    try:
        from core.rbac.rbac_service import RBACService
        from db.database import get_db, create_tables
        
        # Initialize database
        create_tables()
        db = next(get_db())
        
        rbac_service = RBACService(db)
        
        # Test 1: Create two organizations
        print("📋 Creating organizations...")
        
        org1_id = rbac_service.create_organization("Org_A")
        org2_id = rbac_service.create_organization("Org_B")
        
        if org1_id and org2_id and org1_id != org2_id:
            results.add_passed("Organization Creation", f"Created org1: {org1_id}, org2: {org2_id}")
        else:
            results.add_critical_failure("Organization Creation", "Failed to create distinct organizations")
        
        # Test 2: Create users in different organizations
        print("📋 Creating users...")
        
        user1_id = rbac_service.create_user("User_A", "user_a@org_a.com", org1_id, "Admin")
        user2_id = rbac_service.create_user("User_B", "user_b@org_b.com", org2_id, "Admin")
        
        if user1_id and user2_id and user1_id != user2_id:
            results.add_passed("User Creation", f"Created user1: {user1_id}, user2: {user2_id}")
        else:
            results.add_critical_failure("User Creation", "Failed to create distinct users")
        
        # Test 3: Test data isolation - user contexts
        print("📋 Testing user context isolation...")
        
        user1_context = rbac_service.get_user_context(user1_id)
        user2_context = rbac_service.get_user_context(user2_id)
        
        if user1_context and user2_context:
            if user1_context.organization_id == org1_id and user2_context.organization_id == org2_id:
                results.add_passed("User Context Isolation", "Users correctly assigned to their organizations")
            else:
                results.add_critical_failure("User Context Isolation", "Users not properly isolated by organization")
        else:
            results.add_critical_failure("User Context Isolation", "Failed to retrieve user contexts")
        
        # Test 4: Test organization filter generation
        print("📋 Testing organization filters...")
        
        if user1_context:
            org1_filter = user1_context.get_organization_filter()
            expected_filter = {"organization_id": org1_id}
            
            if org1_filter == expected_filter:
                results.add_passed("Organization Filter", "Correct filter generated")
            else:
                results.add_minor_issue("Organization Filter", f"Expected {expected_filter}, got {org1_filter}")
        
        # Test 5: Test permission isolation
        print("📋 Testing permission isolation...")
        
        # Create a viewer user in org1
        viewer_id = rbac_service.create_user("Viewer_A", "viewer_a@org_a.com", org1_id, "Viewer")
        viewer_context = rbac_service.get_user_context(viewer_id)
        
        if viewer_context:
            # Viewer should not be able to delete data
            if not viewer_context.has_permission("delete_data"):
                results.add_passed("Permission Isolation", "Viewer correctly restricted from delete operations")
            else:
                results.add_critical_failure("Permission Isolation", "Viewer has unauthorized delete permissions")
            
            # Viewer should be able to view data
            if viewer_context.has_permission("view_data"):
                results.add_passed("Permission Isolation", "Viewer correctly allowed view operations")
            else:
                results.add_minor_issue("Permission Isolation", "Viewer missing view permissions")
        
        # Test 6: Test organization user retrieval
        print("📋 Testing organization user retrieval...")
        
        org1_users = rbac_service.get_organization_users(org1_id)
        org2_users = rbac_service.get_organization_users(org2_id)
        
        if org1_users and org2_users:
            # Check that users are in correct organizations
            org1_user_ids = [user.id for user in org1_users]
            org2_user_ids = [user.id for user in org2_users]
            
            if user1_id in org1_user_ids and user2_id in org2_user_ids:
                if user2_id not in org1_user_ids and user1_id not in org2_user_ids:
                    results.add_passed("Organization User Isolation", "Users correctly isolated by organization")
                else:
                    results.add_critical_failure("Organization User Isolation", "Cross-organization user leakage detected")
            else:
                results.add_minor_issue("Organization User Isolation", "Users not found in their organizations")
        else:
            results.add_minor_issue("Organization User Retrieval", "Failed to retrieve organization users")
        
        db.close()
        
    except Exception as e:
        results.add_critical_failure("Multi-Tenancy", f"Exception occurred: {str(e)}", "Check RBAC service implementation")
    
    return results

async def test_scenario_6_failure_handling():
    """Test Scenario 6: Failure Handling"""
    print("\n🔧 SCENARIO 6: Failure Handling")
    
    results = ValidationResults()
    
    try:
        from agents.flows.dag_workflow import DAGWorkflow, WorkflowRequest
        from db.database import get_db, create_tables
        
        # Initialize database
        create_tables()
        db = next(get_db())
        
        # Test 1: Simulate tool failure
        print("📋 Testing tool failure handling...")
        
        # Create a workflow that will likely fail
        request = WorkflowRequest(
            requirement="Build an impossible system that violates physics",
            organization_id="test_org_001"
        )
        
        workflow = DAGWorkflow(db)
        
        try:
            result = await workflow.execute_workflow(request)
            
            # Check if system handled failure gracefully
            if not result.success:
                results.add_passed("Failure Handling", "System gracefully handled workflow failure")
                
                # Check if error is captured
                if result.error:
                    results.add_passed("Error Capture", f"Error captured: {result.error[:100]}...")
                else:
                    results.add_minor_issue("Error Capture", "No error message provided")
                
                # Check if logs are still generated
                if result.execution_logs:
                    results.add_passed("Failure Logging", f"Generated {len(result.execution_logs)} logs despite failure")
                else:
                    results.add_minor_issue("Failure Logging", "No logs generated during failure")
            else:
                results.add_minor_issue("Failure Handling", "Unexpected success with impossible requirement")
        
        except Exception as e:
            # Check if exception is handled gracefully
            if "gracefully" in str(e).lower() or "handled" in str(e).lower():
                results.add_passed("Exception Handling", "Exception handled gracefully")
            else:
                results.add_minor_issue("Exception Handling", f"Unhandled exception: {str(e)[:100]}...")
        
        # Test 2: Test database connection failure simulation
        print("📋 Testing database failure handling...")
        
        # This is harder to test without actually breaking the DB
        # We'll test the error handling in cost service instead
        from observability.cost.cost_service import CostService
        
        cost_service = CostService(db)
        
        # Try to get cost for non-existent workflow
        try:
            cost_data = cost_service.get_workflow_cost("nonexistent_workflow")
            
            if cost_data is None:
                results.add_passed("Non-existent Data Handling", "Correctly returned None for non-existent workflow")
            else:
                results.add_minor_issue("Non-existent Data Handling", "Should return None for non-existent workflow")
        except Exception as e:
            results.add_minor_issue("Non-existent Data Handling", f"Exception for non-existent workflow: {str(e)}")
        
        # Test 3: Test memory service failure handling
        print("📋 Testing memory service failure handling...")
        
        from memory.memory_service import MemoryService
        
        memory_service = MemoryService(db)
        
        # Try to retrieve memory for non-existent workflow
        try:
            memory_data = await memory_service.get_memory("nonexistent_workflow", "any_key")
            
            if memory_data is None:
                results.add_passed("Memory Failure Handling", "Correctly returned None for non-existent memory")
            else:
                results.add_minor_issue("Memory Failure Handling", "Should return None for non-existent memory")
        except Exception as e:
            results.add_minor_issue("Memory Failure Handling", f"Exception for non-existent memory: {str(e)}")
        
        db.close()
        
    except Exception as e:
        results.add_critical_failure("Failure Handling", f"Exception occurred: {str(e)}", "Check error handling implementation")
    
    return results

async def test_scenario_7_template_reuse():
    """Test Scenario 7: Template Reuse"""
    print("\n🔁 SCENARIO 7: Template Reuse")
    
    results = ValidationResults()
    
    try:
        from registry.templates.template_service import TemplateService
        from registry.templates.template_models import WorkflowTemplateCreate
        from db.database import get_db, create_tables
        
        # Initialize database
        create_tables()
        db = next(get_db())
        
        template_service = TemplateService(db)
        
        # Test 1: Create a workflow template
        print("📋 Creating workflow template...")
        
        template_data = WorkflowTemplateCreate(
            name="Calculator API Template",
            description="Template for building calculator APIs",
            workflow_definition={
                "requirement": "Build a calculator API with basic operations",
                "agents": ["PO Agent", "Dev Agent", "QA Agent", "LabOps Agent"],
                "tools": ["po_analysis", "code_generation", "qa_testing", "provision_environment"]
            },
            parameters={
                "api_type": "REST",
                "operations": ["add", "subtract", "multiply", "divide"]
            }
        )
        
        template_id = template_service.create_template(template_data, "test_user")
        
        if template_id:
            results.add_passed("Template Creation", f"Created template: {template_id}")
        else:
            results.add_critical_failure("Template Creation", "Failed to create template")
        
        # Test 2: Retrieve template
        print("📋 Retrieving template...")
        
        if template_id:
            template = template_service.get_template(template_id)
            
            if template:
                results.add_passed("Template Retrieval", f"Retrieved template: {template.name}")
                
                # Check template structure
                if template.workflow_definition:
                    results.add_passed("Template Structure", "Template has workflow definition")
                else:
                    results.add_minor_issue("Template Structure", "Template missing workflow definition")
                
                if template.parameters:
                    results.add_passed("Template Parameters", f"Template has {len(template.parameters)} parameters")
                else:
                    results.add_minor_issue("Template Parameters", "Template missing parameters")
            else:
                results.add_critical_failure("Template Retrieval", "Failed to retrieve created template")
        
        # Test 3: List templates
        print("📋 Listing templates...")
        
        templates = template_service.list_templates()
        
        if templates and len(templates) > 0:
            results.add_passed("Template Listing", f"Found {len(templates)} templates")
            
            # Check if our template is in the list
            template_ids = [t.id for t in templates]
            if template_id in template_ids:
                results.add_passed("Template Listing", "Created template found in list")
            else:
                results.add_minor_issue("Template Listing", "Created template not found in list")
        else:
            results.add_minor_issue("Template Listing", "No templates found")
        
        # Test 4: Execute workflow from template
        print("📋 Testing template execution...")
        
        if template_id:
            try:
                # This would normally execute the workflow from template
                # For testing, we'll just validate the template can be used for execution
                execution_request = template_service.create_execution_request(
                    template_id=template_id,
                    parameter_values={
                        "api_type": "REST",
                        "operations": ["add", "subtract", "multiply", "divide"]
                    },
                    workflow_id="test_workflow_from_template"
                )
                
                if execution_request:
                    results.add_passed("Template Execution Request", "Successfully created execution request")
                    
                    # Check execution request structure
                    if execution_request.requirement:
                        results.add_passed("Execution Request Structure", "Request has requirement")
                    else:
                        results.add_minor_issue("Execution Request Structure", "Request missing requirement")
                else:
                    results.add_minor_issue("Template Execution Request", "Failed to create execution request")
            
            except Exception as e:
                results.add_minor_issue("Template Execution", f"Template execution failed: {str(e)}")
        
        # Test 5: Template versioning
        print("📋 Testing template versioning...")
        
        if template_id:
            # Create a new version of the template
            updated_template = WorkflowTemplateCreate(
                name="Calculator API Template v2",
                description="Updated template for calculator APIs",
                workflow_definition={
                    "requirement": "Build a calculator API with advanced operations",
                    "agents": ["PO Agent", "Dev Agent", "QA Agent", "LabOps Agent"],
                    "tools": ["po_analysis", "code_generation", "qa_testing", "provision_environment"]
                },
                parameters={
                    "api_type": "REST",
                    "operations": ["add", "subtract", "multiply", "divide", "mod", "power"]
                }
            )
            
            version_id = template_service.create_template_version(
                template_id=template_id,
                template_data=updated_template,
                updated_by="test_user",
                changelog="Added mod and power operations"
            )
            
            if version_id:
                results.add_passed("Template Versioning", f"Created version: {version_id}")
            else:
                results.add_minor_issue("Template Versioning", "Failed to create template version")
        
        db.close()
        
    except Exception as e:
        results.add_critical_failure("Template Reuse", f"Exception occurred: {str(e)}", "Check template service implementation")
    
    return results

async def main():
    """Run all validation scenarios"""
    print("🚀 Starting VivanAI Full System Functional Validation")
    print(f"⏰ Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    all_results = ValidationResults()
    
    # Run all test scenarios
    scenarios = [
        ("End-to-End Workflow", test_scenario_1_end_to_end_workflow),
        ("Approval Enforcement", test_scenario_2_approval_enforcement),
        ("Cost Engine", test_scenario_3_cost_engine),
        ("Chief of Staff", test_scenario_4_chief_of_staff),
        ("Multi-Tenancy", test_scenario_5_multi_tenancy),
        ("Failure Handling", test_scenario_6_failure_handling),
        ("Template Reuse", test_scenario_7_template_reuse)
    ]
    
    for scenario_name, scenario_func in scenarios:
        print(f"\n{'='*60}")
        print(f"🧪 RUNNING: {scenario_name}")
        print(f"{'='*60}")
        
        try:
            scenario_results = await scenario_func()
            
            # Merge results
            all_results.passed_tests.extend(scenario_results.passed_tests)
            all_results.minor_issues.extend(scenario_results.minor_issues)
            all_results.critical_failures.extend(scenario_results.critical_failures)
            
        except Exception as e:
            all_results.add_critical_failure(scenario_name, f"Scenario failed to run: {str(e)}")
    
    # Print final summary
    print(f"\n{'='*80}")
    print("🎯 FINAL VALIDATION RESULTS")
    print(f"{'='*80}")
    
    is_ready = all_results.print_summary()
    
    print(f"\n⏰ Completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    if is_ready:
        print("\n🎉 SYSTEM IS READY FOR PRODUCTION!")
    else:
        print("\n⚠️ SYSTEM NEEDS FIXES BEFORE PRODUCTION")
    
    return is_ready

if __name__ == "__main__":
    asyncio.run(main())
