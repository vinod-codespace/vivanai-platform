#!/usr/bin/env python3
"""
Test runner script for VivanAI platform
"""

import subprocess
import sys
import os

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {command}")
    print('='*60)
    
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(result.stdout)
        if result.stderr:
            print("STDERR:", result.stderr)
        return True
    except subprocess.CalledProcessError as e:
        print(f"ERROR: {e}")
        print("STDOUT:", e.stdout)
        print("STDERR:", e.stderr)
        return False

def main():
    """Main VivanAI Test Runner"""
    print("VivanAI Platform Test Suite")
    print("=" * 60)
    
    # Change to project directory
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    # Test commands
    tests = [
        ("python -m pytest tests/test_models.py -v", "Database Models Tests"),
        ("python -m pytest tests/test_tools.py -v", "Agent Tools Tests"),
        ("python -m pytest tests/test_state_management.py -v", "State Management Tests"),
        ("python -m pytest tests/test_memory_service.py -v", "Memory Service Tests"),
        ("python -m pytest tests/test_approval_service.py -v", "Approval Service Tests"),
        ("python -m pytest tests/test_workflow_integration.py -v", "Workflow Integration Tests"),
        ("python -m pytest tests/test_api.py -v", "API Endpoint Tests"),
    ]
    
    # Run all tests
    passed = 0
    failed = 0
    
    for command, description in tests:
        if run_command(command, description):
            passed += 1
        else:
            failed += 1
    
    # Run complete test suite
    print(f"\n{'='*60}")
    print("Running Complete Test Suite")
    print('='*60)
    
    if run_command("python -m pytest tests/ -v --tb=short", "All Tests"):
        passed += 1
    else:
        failed += 1
    
    # Summary
    print(f"\n{'='*60}")
    print("TEST SUMMARY")
    print('='*60)
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Total: {passed + failed}")
    
    if failed == 0:
        print("\n🎉 All tests passed! The VivanAI platform is working correctly.")
        return 0
    else:
        print(f"\n❌ {failed} test suite(s) failed. Please check the output above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
