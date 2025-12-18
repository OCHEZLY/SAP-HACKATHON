#!/usr/bin/env python
"""
Test script to verify AI Agent integration with user profile data
"""

import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'puddle.settings')
django.setup()

from django.contrib.auth.models import User
from core.models import UserProfile, LinkedInProfile, UserPreferences
from core.agents.manager import AgentManager

def test_user_profile_integration():
    """Test that AI agents can access and use user profile data"""
    
    print("🧪 Testing AI Agent Integration with User Profile Data")
    print("=" * 60)
    
    # Initialize agent manager
    agent_manager = AgentManager()
    print(f"✅ Agent Manager initialized with status: {agent_manager.status}")
    
    # Test getting user profile data
    profile_data = agent_manager.get_user_profile_data()
    print(f"📊 User profile data retrieved: {bool(profile_data)}")
    
    if profile_data:
        print(f"   - User ID: {profile_data.get('user_id')}")
        print(f"   - Has preferences: {bool(profile_data.get('preferences'))}")
        print(f"   - Has LinkedIn data: {profile_data.get('linkedin', {}).get('uploaded', False)}")
        
        # Display preferences if available
        if profile_data.get('preferences'):
            prefs = profile_data['preferences']
            print(f"   - Priority keywords: {prefs.get('priority_keywords', [])}")
            print(f"   - Work domains: {prefs.get('work_domains', [])}")
            print(f"   - Important contacts: {prefs.get('important_contacts', [])}")
    
    # Test with sample email data
    sample_emails = [
        {
            'id': 'test1',
            'subject': 'Urgent: Project deadline approaching',
            'sender': 'manager@company.com',
            'body': 'The project deadline is next week. Please prioritize this task.',
            'timestamp': '2024-01-15T10:00:00Z'
        },
        {
            'id': 'test2', 
            'subject': 'Newsletter: Latest tech trends',
            'sender': 'newsletter@techblog.com',
            'body': 'Check out the latest trends in technology and AI development.',
            'timestamp': '2024-01-15T09:00:00Z'
        }
    ]
    
    print("\n📧 Testing email analysis with personalization...")
    try:
        result = agent_manager.analyze_emails_with_personalization(sample_emails)
        
        if result.get('success'):
            print("✅ Email analysis successful")
            print(f"   - Personalization applied: {result.get('personalization_applied', False)}")
            print(f"   - Processed {len(result.get('emails', []))} emails")
            
            # Show priority scores
            for email in result.get('emails', []):
                subject = email.get('subject', 'No subject')[:40]
                priority = email.get('priority', 0)
                boost = email.get('personalization_boost', 0)
                reasons = email.get('personalization_reasons', [])
                
                print(f"   📨 '{subject}' - Priority: {priority}")
                if boost > 0:
                    print(f"      🚀 Personalization boost: +{boost}")
                    for reason in reasons:
                        print(f"      💡 {reason}")
                        
        else:
            print(f"❌ Email analysis failed: {result.get('error', 'Unknown error')}")
            
    except Exception as e:
        print(f"❌ Error during email analysis: {e}")
    
    print("\n🎯 Integration Test Complete!")
    print("=" * 60)

if __name__ == "__main__":
    test_user_profile_integration()