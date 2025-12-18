#!/usr/bin/env python
"""
Debug script to test categorization flow
"""
import os
import sys
import django

# Add the project directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'puddle.settings')
django.setup()

from core.agents.manager import AgentManager
from core.agents.agent5_orchestrator import AgentOrchestrator
import json

def test_categorization():
    """Test categorization flow with sample email"""
    
    # Sample email data
    sample_email = {
        'id': 'test_email_001',
        'subject': 'Invoice Payment Due - Action Required',
        'from': 'accounts@company.com',
        'body': 'Your invoice #12345 is due for payment. Please process payment by end of week.',
        'date': '2024-01-15',
        'importance': 'high'
    }
    
    print("🔍 Testing Email Categorization Flow")
    print("=" * 50)
    
    try:
        # Initialize agent manager
        agent_manager = AgentManager()
        print("✅ Agent Manager initialized")
        
        # Test Agent 4 directly
        if 'agent4' in agent_manager.agents:
            print("\n📧 Testing Agent 4 categorization directly:")
            agent4_result = agent_manager.agents['agent4'].categorize_email(sample_email)
            print(f"Agent 4 Result: {json.dumps(agent4_result, indent=2)}")
        
        # Test orchestrator
        print("\n🎯 Testing Orchestrator:")
        orchestrator = AgentOrchestrator()
        orchestrator.agent_manager = agent_manager
        
        # Test batch processing with one email
        batch_results = orchestrator.process_email_batch([sample_email])
        print(f"Batch Results Length: {len(batch_results)}")
        
        if batch_results:
            print("First Result Structure:")
            first_result = batch_results[0]
            print(f"  Keys: {list(first_result.keys())}")
            if 'categorization' in first_result:
                print(f"  Categorization: {json.dumps(first_result['categorization'], indent=2)}")
        
        # Test organize results
        print("\n📊 Testing Result Organization:")
        organized = orchestrator._organize_results(batch_results)
        print(f"Organized Keys: {list(organized.keys())}")
        
        if 'categorized_emails' in organized:
            print("Categories found:")
            for category, emails in organized['categorized_emails'].items():
                print(f"  - {category}: {len(emails)} emails")
        
        return organized
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    result = test_categorization()
    if result:
        print("\n🎉 Test completed successfully!")
    else:
        print("\n💥 Test failed!")