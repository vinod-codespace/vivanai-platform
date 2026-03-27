#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VivanAI Full System Functional Validation - Simplified
Tests all critical scenarios end-to-end
"""

import sys
import asyncio
import time
from datetime import datetime

# Add project root to path
sys.path.append('.')

print("VivanAI Full System Functional Validation")
print("=" * 60)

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
        print("\n" + "=" * 60)
        print("VALIDATION SUMMARY")
        print("=" * 60)
        
        print(f"\n[PASS] Passed Tests ({len(self.passed_tests)}):")
        for test, details in self.passed_tests:
            print(f"  - {test}")
            if details:
                print(f"    {details}")
        
        if self.minor_issues:
            print(f"\n[WARN] Minor Issues ({len(self.minor_issues)}):")
            for test, issue, fix in self.minor_issues:
                print(f"  - {test}")
                print(f"    Issue: {issue}")
                if fix:
                    print(f"    Fix: {fix}")
        
        if self.critical_failures:
            print(f"\n[FAIL] Critical Failures ({len(self.critical_failures)}):")
            for test, issue, fix in self.critical_failures:
                print(f"  - {test}")
                print(f"    Issue: {issue}")
                if fix:
                    print(f"    Fix: {fix}")
        
        # Overall assessment
        total_tests = len(self.passed_tests) + len(self.minor_issues) + len(self.critical_failures)
        pass_rate = (len(self.passed_tests) / total_tests * 100) if total_tests > 0 else 0
        
        print(f"\nRESULTS:")
        print(f"  Pass Rate: {pass_rate:.1f}%")
        print(f"  Status: {'READY' if len(self.critical_failures) == 0 else 'NOT READY'}")
        
        return len(self.critical_failures) == 0

async def test_basic_functionality():
    """Test basic system functionality"""
    print("\n" + "=" * 40)
    print("SCENARIO: Basic Functionality")
    print("=" * 40)
    
    results = ValidationResults()
    
    try:
        # Test 1: Import all modules
        print("Testing module imports...")
        
        try:
            from api.main import app
            results.add_passed("API Module Import")
        except Exception as e:
            results.add_critical_failure("API Module Import", str(e))
        
        try:
            from agents.flows.dag_workflow import DAGWorkflow
            results.add_passed("Workflow Engine Import")
        except Exception as e:
            results.add_critical_failure("Workflow Engine Import", str(e))
        
        try:
            from agents.roles.po_agent import POAgent
            from agents.roles.dev_agent import DevAgent
            from agents.roles.qa_agent import QAAgent
            from agents.roles.labops_agent import LabOpsAgent
            results.add_passed("All Agents Import")
        except Exception as e:
            results.add_critical_failure("Agents Import", str(e))
        
        try:
            from tools.agent_tools import POAnalysisTool, CodeGenerationTool, QATestingTool
            from tools.labops.provision_environment_tool import ProvisionEnvironmentTool
            results.add_passed("Tools Import")
        except Exception as e:
            results.add_critical_failure("Tools Import", str(e))
        
        try:
            from core.rbac.rbac_service import RBACService
            from core.approvals.approval_service import ApprovalService
            results.add_passed("Services Import")
        except Exception as e:
            results.add_critical_failure("Services Import", str(e))
        
        # Test 2: Database initialization
        print("Testing database initialization...")
        
        try:
            from db.database import get_db, create_tables
            create_tables()
            db = next(get_db())
            results.add_passed("Database Initialization")
            db.close()
        except Exception as e:
            results.add_critical_failure("Database Initialization", str(e))
        
        # Test 3: RBAC Service
        print("Testing RBAC service...")
        
        try:
            from db.database import get_db, create_tables
            from core.rbac.rbac_service import RBACService
            
            create_tables()
            db = next(get_db())
            
            rbac_service = RBACService(db)
            
            # Create organization
            org_id = rbac_service.create_organization("Test Organization")
            if org_id:
                results.add_passed("Organization Creation", f"Created org: {org_id}")
            else:
                results.add_minor_issue("Organization Creation", "Failed to create organization")
            
            # Create user
            user_id = rbac_service.create_user("Test User", "test@example.com", org_id, "Admin")
            if user_id:
                results.add_passed("User Creation", f"Created user: {user_id}")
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
            
        except Exception as e:
            results.add_critical_failure("RBAC Service", str(e))
        
        # Test 4: Approval Service
        print("Testing approval service...")
        
        try:
            from db.database import get_db, create_tables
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
            
            db.close()
            
        except Exception as e:
            results.add_critical_failure("Approval Service", str(e))
        
        # Test 5: Cost Service
        print("Testing cost service...")
        
        try:
            from db.database import get_db, create_tables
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
                organization_id="test_org_001"  # Add organization_id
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
            results.add_critical_failure("Cost Service", str(e))
        
    except Exception as e:
        results.add_critical_failure("Basic Functionality", f"Unexpected error: {str(e)}")
    
    return results

async def test_workflow_execution():
    """Test workflow execution"""
    print("\n" + "=" * 40)
    print("SCENARIO: Workflow Execution")
    print("=" * 40)
    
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
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    all_results = ValidationResults()
    
    # Run test scenarios
    scenarios = [
        ("Basic Functionality", test_basic_functionality),
        ("Workflow Execution", test_workflow_execution)
    ]
    
    for scenario_name, scenario_func in scenarios:
        print(f"\n{'='*60}")
        print(f"RUNNING: {scenario_name}")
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
    print("FINAL VALIDATION RESULTS")
    print(f"{'='*80}")
    
    is_ready = all_results.print_summary()
    
    print(f"\nCompleted at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    if is_ready:
        print("\nSYSTEM IS READY FOR PRODUCTION!")
    else:
        print("\nSYSTEM NEEDS FIXES BEFORE PRODUCTION")
    
    return is_ready

if __name__ == "__main__":
    asyncio.run(main())
