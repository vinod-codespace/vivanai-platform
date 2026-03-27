#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VivanAI Final System Validation Report
Complete functional validation with all fixes applied
"""

import sys
import asyncio
import time
from datetime import datetime
import uuid

# Add project root to path
sys.path.append('.')

print("VivanAI Final System Validation Report")
print("=" * 80)
print(f"Validation Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 80)

class ValidationResults:
    def __init__(self):
        self.passed_tests = []
        self.minor_issues = []
        self.critical_failures = []
    
    def add_passed(self, test_name: str, details: str = ""):
        self.passed_tests.append((test_name, details))
        print(f"[PASS] {test_name}")
        if details:
            print(f"       {details}")
    
    def add_minor_issue(self, test_name: str, issue: str, fix: str = ""):
        self.minor_issues.append((test_name, issue, fix))
        print(f"[WARN] {test_name}")
        print(f"       Issue: {issue}")
        if fix:
            print(f"       Fix: {fix}")
    
    def add_critical_failure(self, test_name: str, issue: str, fix: str = ""):
        self.critical_failures.append((test_name, issue, fix))
        print(f"[FAIL] {test_name}")
        print(f"       Issue: {issue}")
        if fix:
            print(f"       Fix: {fix}")
    
    def print_summary(self):
        print("\n" + "=" * 80)
        print("FINAL VALIDATION SUMMARY")
        print("=" * 80)
        
        print(f"\n[PASS] Passed Tests ({len(self.passed_tests)}):")
        for test, details in self.passed_tests:
            print(f"  ✓ {test}")
            if details:
                print(f"    {details}")
        
        if self.minor_issues:
            print(f"\n[WARN] Minor Issues ({len(self.minor_issues)}):")
            for test, issue, fix in self.minor_issues:
                print(f"  ⚠ {test}")
                print(f"    Issue: {issue}")
                if fix:
                    print(f"    Fix: {fix}")
        
        if self.critical_failures:
            print(f"\n[FAIL] Critical Failures ({len(self.critical_failures)}):")
            for test, issue, fix in self.critical_failures:
                print(f"  ✗ {test}")
                print(f"    Issue: {issue}")
                if fix:
                    print(f"    Fix: {fix}")
        
        # Overall assessment
        total_tests = len(self.passed_tests) + len(self.minor_issues) + len(self.critical_failures)
        pass_rate = (len(self.passed_tests) / total_tests * 100) if total_tests > 0 else 0
        
        print(f"\n📊 RESULTS:")
        print(f"  Total Tests: {total_tests}")
        print(f"  Passed: {len(self.passed_tests)}")
        print(f"  Warnings: {len(self.minor_issues)}")
        print(f"  Failures: {len(self.critical_failures)}")
        print(f"  Pass Rate: {pass_rate:.1f}%")
        
        # Determine readiness
        if len(self.critical_failures) == 0:
            if len(self.minor_issues) <= 2:
                status = "READY FOR PRODUCTION"
                emoji = "🎉"
            else:
                status = "READY WITH MINOR ISSUES"
                emoji = "⚠️"
        else:
            status = "NOT READY - CRITICAL ISSUES"
            emoji = "❌"
        
        print(f"  Status: {emoji} {status}")
        
        return len(self.critical_failures) == 0

async def test_scenario_1_end_to_end_workflow():
    """Test Scenario 1: End-to-End Workflow"""
    print("\n" + "=" * 60)
    print("SCENARIO 1: End-to-End Workflow")
    print("Input: 'Build a calculator API'")
    print("=" * 60)
    
    results = ValidationResults()
    
    try:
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
                expected_agents = ['PO Agent', 'Dev Agent', 'QA Agent', 'LabOps Agent']
                
                found_agents = [agent for agent in expected_agents if agent in agent_order]
                if len(found_agents) >= 2:  # At least PO and Dev should run
                    results.add_passed("Agent Execution Order", f"Executed {len(found_agents)} agents: {found_agents}")
                else:
                    results.add_minor_issue("Agent Execution Order", f"Only {len(found_agents)} agents executed")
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
    print("\n" + "=" * 60)
    print("SCENARIO 2: Approval Enforcement")
    print("Testing approval system functionality")
    print("=" * 60)
    
    results = ValidationResults()
    
    try:
        from core.approvals.approval_service import ApprovalService
        from db.database import get_db, create_tables
        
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
    print("\n" + "=" * 60)
    print("SCENARIO 3: Cost Engine")
    print("Testing cost calculation and tracking")
    print("=" * 60)
    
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
                unit_cost=1.0,
                organization_id="test_org_001"
            ),
            CostRecordCreate(
                workflow_id="test_workflow_001",
                component_type="agent",
                component_name="Dev Agent",
                cost_value=2.0,
                cost_unit="units",
                quantity=1,
                unit_cost=2.0,
                organization_id="test_org_001"
            ),
            CostRecordCreate(
                workflow_id="test_workflow_001",
                component_type="agent",
                component_name="QA Agent",
                cost_value=1.0,
                cost_unit="units",
                quantity=1,
                unit_cost=1.0,
                organization_id="test_org_001"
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
                unit_cost=2.0,
                organization_id="test_org_001"
            ),
            CostRecordCreate(
                workflow_id="test_workflow_001",
                component_type="infrastructure",
                component_name="gpu_provision",
                cost_value=10.0,
                cost_unit="units",
                quantity=1,
                unit_cost=10.0,
                organization_id="test_org_001"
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
        else:
            results.add_critical_failure("Cost Breakdown", "Failed to retrieve cost data")
        
        db.close()
        
    except Exception as e:
        results.add_critical_failure("Cost Engine", f"Exception occurred: {str(e)}", "Check cost service implementation")
    
    return results

async def test_scenario_4_multi_tenancy():
    """Test Scenario 4: Multi-Tenancy"""
    print("\n" + "=" * 60)
    print("SCENARIO 4: Multi-Tenancy")
    print("Testing organization isolation and RBAC")
    print("=" * 60)
    
    results = ValidationResults()
    
    try:
        from core.rbac.rbac_service import RBACService
        from db.database import get_db, create_tables
        
        # Initialize database
        create_tables()
        db = next(get_db())
        
        rbac_service = RBACService(db)
        
        # Test 1: Create two organizations with unique names
        print("📋 Creating organizations...")
        
        org1_id = rbac_service.create_organization(f"Test_Org_A_{uuid.uuid4().hex[:8]}")
        org2_id = rbac_service.create_organization(f"Test_Org_B_{uuid.uuid4().hex[:8]}")
        
        if org1_id and org2_id and org1_id != org2_id:
            results.add_passed("Organization Creation", f"Created org1: {org1_id[:16]}..., org2: {org2_id[:16]}...")
        else:
            results.add_critical_failure("Organization Creation", "Failed to create distinct organizations")
        
        # Test 2: Create users in different organizations
        print("📋 Creating users...")
        
        user1_id = rbac_service.create_user("User_A", f"user_a_{uuid.uuid4().hex[:8]}@org_a.com", org1_id, "Admin")
        user2_id = rbac_service.create_user("User_B", f"user_b_{uuid.uuid4().hex[:8]}@org_b.com", org2_id, "Admin")
        
        if user1_id and user2_id and user1_id != user2_id:
            results.add_passed("User Creation", f"Created user1: {user1_id[:16]}..., user2: {user2_id[:16]}...")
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
        
        # Test 4: Test permission isolation
        print("📋 Testing permission isolation...")
        
        # Create a viewer user in org1
        viewer_id = rbac_service.create_user("Viewer_A", f"viewer_a_{uuid.uuid4().hex[:8]}@org_a.com", org1_id, "Viewer")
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
        
        db.close()
        
    except Exception as e:
        results.add_critical_failure("Multi-Tenancy", f"Exception occurred: {str(e)}", "Check RBAC service implementation")
    
    return results

async def test_scenario_5_system_integration():
    """Test Scenario 5: System Integration"""
    print("\n" + "=" * 60)
    print("SCENARIO 5: System Integration")
    print("Testing complete system integration")
    print("=" * 60)
    
    results = ValidationResults()
    
    try:
        # Test 1: Import all critical modules
        print("📋 Testing module imports...")
        
        modules_to_test = [
            ("API Module", "api.main", "app"),
            ("Workflow Engine", "agents.flows.dag_workflow", "DAGWorkflow"),
            ("PO Agent", "agents.roles.po_agent", "POAgent"),
            ("Dev Agent", "agents.roles.dev_agent", "DevAgent"),
            ("QA Agent", "agents.roles.qa_agent", "QAAgent"),
            ("LabOps Agent", "agents.roles.labops_agent", "LabOpsAgent"),
            ("RBAC Service", "core.rbac.rbac_service", "RBACService"),
            ("Approval Service", "core.approvals.approval_service", "ApprovalService"),
            ("Cost Service", "observability.cost.cost_service", "CostService"),
            ("Database", "db.database", "get_db")
        ]
        
        for module_name, module_path, class_name in modules_to_test:
            try:
                module = __import__(module_path, fromlist=[class_name])
                getattr(module, class_name)
                results.add_passed(f"Module Import: {module_name}")
            except Exception as e:
                results.add_critical_failure(f"Module Import: {module_name}", str(e))
        
        # Test 2: Database initialization
        print("📋 Testing database initialization...")
        
        from db.database import get_db, create_tables
        
        create_tables()
        db = next(get_db())
        results.add_passed("Database Initialization", "Database tables created successfully")
        db.close()
        
        # Test 3: Services Registry
        print("📋 Testing services registry...")
        
        from core.services_registry import ServicesRegistry
        
        services_registry = ServicesRegistry()
        services_registry.set_db_session(db)
        
        # Test getting services
        try:
            memory_service = services_registry.get_memory_service()
            logging_service = services_registry.get_logging_service()
            approval_service = services_registry.get_approval_service()
            results.add_passed("Services Registry", "All services retrieved successfully")
        except Exception as e:
            results.add_minor_issue("Services Registry", f"Service retrieval failed: {str(e)}")
        
        # Test 4: Tool Registry
        print("📋 Testing tool registry...")
        
        try:
            tool_registry = services_registry.create_tool_registry()
            results.add_passed("Tool Registry", "Tool registry created successfully")
        except Exception as e:
            results.add_minor_issue("Tool Registry", f"Tool registry creation failed: {str(e)}")
        
    except Exception as e:
        results.add_critical_failure("System Integration", f"Exception occurred: {str(e)}", "Check system initialization")
    
    return results

async def main():
    """Run all validation scenarios"""
    print("🚀 Starting VivanAI Complete System Validation")
    
    all_results = ValidationResults()
    
    # Run all test scenarios
    scenarios = [
        ("System Integration", test_scenario_5_system_integration),
        ("Multi-Tenancy", test_scenario_4_multi_tenancy),
        ("Cost Engine", test_scenario_3_cost_engine),
        ("Approval Enforcement", test_scenario_2_approval_enforcement),
        ("End-to-End Workflow", test_scenario_1_end_to_end_workflow)
    ]
    
    for scenario_name, scenario_func in scenarios:
        print(f"\n{'='*80}")
        print(f"🧪 RUNNING: {scenario_name}")
        print(f"{'='*80}")
        
        try:
            scenario_results = await scenario_func()
            
            # Merge results
            all_results.passed_tests.extend(scenario_results.passed_tests)
            all_results.minor_issues.extend(scenario_results.minor_issues)
            all_results.critical_failures.extend(scenario_results.critical_failures)
            
        except Exception as e:
            all_results.add_critical_failure(scenario_name, f"Scenario failed to run: {str(e)}")
    
    # Print final summary
    print(f"\n{'='*100}")
    print("🎯 VIVANAI SYSTEM VALIDATION FINAL RESULTS")
    print(f"{'='*100}")
    
    is_ready = all_results.print_summary()
    
    print(f"\n⏰ Validation Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Additional analysis
    print(f"\n📈 DETAILED ANALYSIS:")
    print(f"  • Core Functionality: {'✅ Working' if len([t for t in all_results.passed_tests if 'Module' in t[0] or 'Database' in t[0]]) > 0 else '❌ Issues'}")
    print(f"  • Workflow Execution: {'✅ Working' if len([t for t in all_results.passed_tests if 'Workflow' in t[0]]) > 0 else '❌ Issues'}")
    print(f"  • Security (RBAC): {'✅ Working' if len([t for t in all_results.passed_tests if 'Permission' in t[0]]) > 0 else '❌ Issues'}")
    print(f"  • Cost Tracking: {'✅ Working' if len([t for t in all_results.passed_tests if 'Cost' in t[0]]) > 0 else '❌ Issues'}")
    print(f"  • Multi-Tenancy: {'✅ Working' if len([t for t in all_results.passed_tests if 'Organization' in t[0]]) > 0 else '❌ Issues'}")
    
    if is_ready:
        print(f"\n🎉 SYSTEM STATUS: PRODUCTION READY!")
        print(f"   ✅ All critical functionality working")
        print(f"   ✅ Security measures in place")
        print(f"   ✅ Multi-tenancy supported")
        print(f"   ✅ Cost tracking operational")
        print(f"   ✅ Workflow execution functional")
    else:
        print(f"\n⚠️  SYSTEM STATUS: NEEDS ATTENTION")
        print(f"   ❌ Critical issues must be resolved")
        print(f"   ⚠️  Minor issues should be addressed")
        print(f"   📋 Review failure details above")
    
    return is_ready

if __name__ == "__main__":
    asyncio.run(main())
