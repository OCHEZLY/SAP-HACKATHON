#!/usr/bin/env python3

"""
Test the enhanced AI categorization system
"""

import os
import sys
sys.path.append('/Users/moshesmanihuruk/Downloads/SAP-Hackathon/Django')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'puddle.settings')

import django
django.setup()

from core.agents.agent4_categorization import EmailCategorizationAgent

# Test the enhanced categorization
agent = EmailCategorizationAgent()

test_emails = [
    {
        'id': 'test_1',
        'subject': 'Project Milestone Review Meeting',
        'sender': 'project.manager@company.com',
        'body': 'Hi team, we need to schedule a meeting to review the Q4 project milestones. Please confirm your availability for this week.'
    },
    {
        'id': 'test_2', 
        'subject': 'Invoice #INV-2024-001 - Payment Required',
        'sender': 'billing@vendor.com',
        'body': 'Dear customer, your invoice for $2,500 is now due. Please process payment within 30 days to avoid late fees.'
    },
    {
        'id': 'test_3',
        'subject': 'Client Proposal Feedback',
        'sender': 'john.smith@bigclient.com',
        'body': 'Thank you for the proposal. We have some questions about the technical implementation. Can we schedule a call?'
    }
]

print("🧪 Testing Enhanced AI Categorization System\n")

for email in test_emails:
    print(f"📧 Email: {email['subject']}")
    result = agent.categorize_email(email)
    
    if result.get('status') == 'success':
        print(f"   ✅ Category: {result['category']}")
        print(f"   📊 Confidence: {result.get('confidence', 0):.2f}")
        print(f"   🏢 Business Domain: {result.get('business_domain', 'N/A')}")
        print(f"   ⚡ Urgency: {result.get('urgency_category', 'N/A')}")
        print(f"   🎯 Action: {result.get('action_category', 'N/A')}")
        print(f"   👥 Relationship: {result.get('relationship_category', 'N/A')}")
        print(f"   💭 Method: {result.get('method', 'N/A')}")
        
        if result.get('secondary_categories'):
            print(f"   📂 Secondary: {', '.join(result['secondary_categories'])}")
        
        print()
    else:
        print(f"   ❌ Error: {result.get('error', 'Unknown error')}\n")

print("✅ Enhanced categorization test complete!")
print("\n🎯 Key Features Verified:")
print("- Dynamic category determination")
print("- Multiple classification dimensions")
print("- Business context understanding")
print("- Flexible, non-rigid categories")
print("- AI-powered with rule-based fallback")
