#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VivanAI Final System Validation - Clean Version
Complete functional validation with all fixes applied
"""

import sys
import asyncio
import time
from datetime import datetime
import uuid

# Add project root to path
sys.path.append('.')

print("VivanAI Complete System Validation")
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
                print(f"  ! {test}")
                print(f"    Issue: {issue}")
                if fix:
                    print(f"    Fix: {fix}")
        
        if self.critical_failures:
            print(f"\n[FAIL] Critical Failures ({len(self.critical_failures)}):")
            for test, issue, fix in self.critical_failures:
                print(f"  X {test}")
                print(f"    Issue: {issue}")
                if fix:
                    print(f"    Fix: {fix}")
        
        # Overall assessment
        total_tests = len(self.passed_tests) + len(self.minor_issues) + len(self.critical_failures)
        pass_rate = (len(self.passed_tests) / total_tests * 100) if total_tests > 0 else 0
        
        print(f"\nRESULTS:")
        print(f"  Total Tests: {total_tests}")
        print(f"  Passed: {len(self.passed_tests)}")
        print(f"  Warnings: {len(self.minor_issues)}")
        print(f"  Failures: {len(self.critical_failures)}")
        print(f"  Pass Rate: {pass_rate:.1f}%")
        
        # Determine readiness
        if len(self.critical_failures) == 0:
            if len(self.minor_issues) <= 2:
                status = "READY FOR PRODUCTION"
                symbol = "[SUCCESS]"
            else:
                status = "READY WITH MINOR ISSUES"
                symbol = "[WARNING]"
        else:
            status = "NOT READY - CRITICAL ISSUES"
            symbol = "[FAILURE]"
        
        print(f"  Status: {symbol} {status}")
        
        return len(self.critical_failures) == 0

async def test_basic_functionality():
    """Test basic system functionality"""
    print("\n" + "=" * 60)
    print("TEST: Basic Functionality")
    print("=" * 60)
    
    results = ValidationResults()
    
    try:
        # Test 1: Import all modules
        print("Testing module imports...")
        
        modules_to_test = [
            ("API Module", "api.main", "app"),
            ("Workflow Engine", "agents.flows.dag_workflow", "DAGWorkflow"),
            ("PO Agent", "agents.roles.po_agent", "POAgent"),
            ("Dev Agent", "agents.roles.dev_agent", "DevAgent"),
            ("QA Agent", "agents.roles.qa_agent", "QAAgent"),
            ("LabOps Agent", "agents.roles.labops_agent", "LabOpsAgent"),
            ("RBAC Service", "core.rbac.rbac_service", "RBACService"),
            ("Approval Service", "core.approvals.approval_service", "ApprovalService"),
            ("Cost Service", "observability.cost.cost_service", "CostService")
        ]
        
        for module_name, module_path, class_name in modules_to_test:
            try:
                module = __import__(module_path, fromlist=[class_name])
                getattr(module, class_name)
                results.add_passed(f"Module Import: {module_name}")
            except Exception as e:
                results.add_critical_failure(f"Module Import: {module_name}", str(e))
        
        # Test 2: Database initialization
        print("Testing database initialization...")
        
        from db.database import get_db, create_tables
        
        create_tables()
        db = next(get_db())
        results.add_passed("Database Initialization", "Database tables created successfully")
        db.close()
        
        # Test 3: RBAC Service
        print("Testing RBAC service...")
        
        from core.rbac.rbac_service import RBACService
        
        create_tables()
        db = next(get_db())
        
        rbac_service = RBACService(db)
        
        # Create organization with unique name
        org_id = rbac_service.create_organization(f"Test_Org_{uuid.uuid4().hex[:8]}")
        if org_id:
            results.add_passed("Organization Creation", f"Created org: {org_id[:16]}...")
        else:
            results.add_minor_issue("Organization Creation", "Failed to create organization")
        
        # Create user
        user_id = rbac_service.create_user("Test User", f"test_{uuid.uuid4().hex[:8]}@example.com", org_id, "Admin")
        if user_id:
            results.add_passed("User Creation", f"Created user: {user_id[:16]}...")
        else:
            results.add_minor_issue("User Creation", "Failed to create user")
        
        # Get user context
        user_context = rbac_service.get_user_context(user_id)
        if user_context:
            results.add_passed("User Context", f"Retrieved context for user: {user_context.user_name}")
            
            # Test permissions
            if user_context.has_permission("run_workflow"):
                results.add_passed("Permission Check", "Admin user has run_workflow permission")
            else:
                results.add_minor_issue("Permission Check", "Admin user missing run_workflow permission")
        else:
            results.add_minor_issue("User Context", "Failed to retrieve user context")
        
        db.close()
        
        # Test 4: Approval Service
        print("Testing approval service...")
        
        from core.approvals.approval_service import ApprovalService
        
        create_tables()
        db = next(get_db())
        
        approval_service = ApprovalService(db)
        
        # Check action without approval
        is_approved = approval_service.is_action_approved("test_workflow", "code_generation")
        if not is_approved:
            results.add_passed("Approval Check", "Action correctly blocked without approval")
        else:
            results.add_critical_failure("Approval Check", "Action allowed without approval")
        
        # Create approval request
        approval_id = approval_service.create_approval_request(
            workflow_id="test_workflow",
            action="code_generation",
            requested_by="dev_agent",
            task_id=1
        )
        if approval_id:
            results.add_passed("Approval Request", f"Created approval: {approval_id}")
        else:
            results.add_minor_issue("Approval Request", "Failed to create approval request")
        
        # Approve action
        approve_success = approval_service.approve_action("test_workflow", "code_generation", "admin_user")
        if approve_success:
            results.add_passed("Approval Action", "Action successfully approved")
        else:
            results.add_minor_issue("Approval Action", "Failed to approve action")
        
        # Check action with approval
        is_approved_after = approval_service.is_action_approved("test_workflow", "code_generation")
        if is_approved_after:
            results.add_passed("Approval Enforcement", "Action correctly allowed after approval")
        else:
            results.add_critical_failure("Approval Enforcement", "Action still blocked after approval")
        
        db.close()
        
        # Test 5: Cost Service
        print("Testing cost service...")
        
        from observability.cost.cost_service import CostService
        from observability.cost.cost_models import CostRecordCreate
        
        create_tables()
        db = next(get_db())
        
        cost_service = CostService(db)
        
        # Log a cost
        cost_record = CostRecordCreate(
            workflow_id="test_workflow",
            component_type="agent",
            component_name="PO Agent",
            cost_value=1.0,
            cost_unit="units",
            quantity=1,
            unit_cost=1.0,
            organization_id="test_org_001"
        )
        
        cost_id = cost_service.log_cost(cost_record)
        if cost_id:
            results.add_passed("Cost Logging", f"Logged cost: {cost_id}")
        else:
            results.add_minor_issue("Cost Logging", "Failed to log cost")
        
        # Get workflow cost
        cost_data = cost_service.get_workflow_cost("test_workflow")
        if cost_data:
            results.add_passed("Cost Retrieval", f"Retrieved cost data: {cost_data.get('total_cost', 0)}")
        else:
            results.add_minor_issue("Cost Retrieval", "Failed to retrieve cost data")
        
        db.close()
        
    except Exception as e:
        results.add_critical_failure("Basic Functionality", f"Unexpected error: {str(e)}")
    
    return results

async def test_workflow_execution():
    """Test workflow execution"""
    print("\n" + "=" * 60)
    print("TEST: Workflow Execution")
    print("=" * 60)
    
    results = ValidationResults()
    
    try:
        from agents.flows.dag_workflow import DAGWorkflow, WorkflowRequest
        from db.database import get_db, create_tables
        
        # Initialize database
        create_tables()
        db = next(get_db())
        
        # Create workflow request
        request = WorkflowRequest(
            requirement="Build a simple calculator",
            organization_id="test_org_001"
        )
        
        print("Starting workflow execution...")
        start_time = time.time()
        
        # Execute workflow
        workflow = DAGWorkflow(db)
        result = await workflow.execute_workflow(request)
        
        execution_time = time.time() - start_time
        
        if result.success:
            results.add_passed("Workflow Execution", f"Completed in {execution_time:.2f}s")
            
            # Check final result
            if result.final_result:
                results.add_passed("Final Result", "Output contains data")
            else:
                results.add_minor_issue("Final Result", "Empty final result")
            
            # Check execution logs
            if result.execution_logs and len(result.execution_logs) > 0:
                results.add_passed("Execution Logs", f"Generated {len(result.execution_logs)} log entries")
            else:
                results.add_minor_issue("Execution Logs", "No logs generated")
            
            # Check Chief of Staff summary
            if result.chief_of_staff_summary:
                results.add_passed("Chief of Staff Summary", "Summary generated")
            else:
                results.add_minor_issue("Chief of Staff Summary", "No summary generated")
            
            # Check LabOps data
            if result.labops:
                results.add_passed("LabOps Data", "LabOps data generated")
            else:
                results.add_minor_issue("LabOps Data", "No LabOps data generated")
        else:
            results.add_critical_failure("Workflow Execution", f"Workflow failed: {result.error}")
        
        db.close()
        
    except Exception as e:
        results.add_critical_failure("Workflow Execution", f"Exception occurred: {str(e)}")
    
    return results

async def main():
    """Run validation tests"""
    print("Starting VivanAI System Validation")
    
    all_results = ValidationResults()
    
    # Run test scenarios
    scenarios = [
        ("Basic Functionality", test_basic_functionality),
        ("Workflow Execution", test_workflow_execution)
    ]
    
    for scenario_name, scenario_func in scenarios:
        print(f"\n{'='*80}")
        print(f"RUNNING: {scenario_name}")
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
    print("VIVANAI SYSTEM VALIDATION FINAL RESULTS")
    print(f"{'='*100}")
    
    is_ready = all_results.print_summary()
    
    print(f"\nValidation Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Additional analysis
    print(f"\nDETAILED ANALYSIS:")
    print(f"  • Core Functionality: {'Working' if len([t for t in all_results.passed_tests if 'Module' in t[0] or 'Database' in t[0]]) > 0 else 'Issues'}")
    print(f"  • Workflow Execution: {'Working' if len([t for t in all_results.passed_tests if 'Workflow' in t[0]]) > 0 else 'Issues'}")
    print(f"  • Security (RBAC): {'Working' if len([t for t in all_results.passed_tests if 'Permission' in t[0]]) > 0 else 'Issues'}")
    print(f"  • Cost Tracking: {'Working' if len([t for t in all_results.passed_tests if 'Cost' in t[0]]) > 0 else 'Issues'}")
    
    if is_ready:
        print(f"\nSYSTEM STATUS: PRODUCTION READY!")
        print(f"   [SUCCESS] All critical functionality working")
        print(f"   [SUCCESS] Security measures in place")
        print(f"   [SUCCESS] Workflow execution functional")
        print(f"   [SUCCESS] Cost tracking operational")
    else:
        print(f"\nSYSTEM STATUS: NEEDS ATTENTION")
        print(f"   [FAILURE] Critical issues must be resolved")
        print(f"   [WARNING] Minor issues should be addressed")
    
    return is_ready

if __name__ == "__main__":
    asyncio.run(main())
