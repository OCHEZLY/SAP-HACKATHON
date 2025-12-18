#!/usr/bin/env python3
"""
Test script to verify OpenAI API connection and categorization functionality
"""

import os
import sys
import django
from django.conf import settings

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'puddle.settings')
django.setup()

from core.agents.agent4_categorization import EmailCategorizationAgent
import json

def test_categorization_api():
    """Test the categorization agent's OpenAI API connection"""
    print("🧪 Testing Email Categorization Agent API Connection")
    print("=" * 50)
    
    # Initialize the agent
    agent = EmailCategorizationAgent()
    
    # Check if OpenAI client is initialized
    if not agent.client:
        print("❌ ERROR: OpenAI client not initialized!")
        print("   - Check if OPENAI_API_KEY is set in config.json")
        return False
    else:
        print("✅ OpenAI client initialized successfully")
        print(f"   - Model: {agent.config.get('model', 'unknown')}")
        print(f"   - API Key present: {'Yes' if agent.config.get('openai_api_key') else 'No'}")
    
    # Test email data
    test_emails = [
        {
            'id': 'test_001',
            'subject': 'Project Update: Q4 Marketing Campaign',
            'sender': 'sarah.johnson@company.com',
            'body': 'Hi team, here is the latest update on our Q4 marketing campaign. We have completed the creative assets and are ready to launch next week. Please review the attached materials and let me know if you have any feedback.',
            'date': '2024-01-15T10:30:00Z'
        },
        {
            'id': 'test_002', 
            'subject': 'Urgent: Server Maintenance Required',
            'sender': 'it-support@company.com',
            'body': 'URGENT: We need to perform emergency server maintenance tonight at 11 PM. All systems will be down for approximately 2 hours. Please save your work and log out before then.',
            'date': '2024-01-15T15:45:00Z'
        },
        {
            'id': 'test_003',
            'subject': 'Welcome to our newsletter!',
            'sender': 'no-reply@newsletter.com', 
            'body': 'Thank you for subscribing to our weekly newsletter. You will receive updates about our latest products and special offers. To unsubscribe, click the link below.',
            'date': '2024-01-15T09:00:00Z'
        }
    ]
    
    print(f"\n📧 Testing categorization on {len(test_emails)} sample emails:")
    print("-" * 50)
    
    success_count = 0
    for i, email in enumerate(test_emails, 1):
        print(f"\n{i}. Testing: '{email['subject'][:50]}...'")
        try:
            result = agent.categorize_email(email)
            
            if result.get('status') == 'error':
                print(f"   ❌ Categorization error: {result.get('error', 'Unknown error')}")
            else:
                print("   ✅ Categorization successful!")
                print(f"      Category: {result.get('category', 'Unknown')}")
                print(f"      Confidence: {result.get('category_confidence', result.get('confidence', 'Unknown'))}")
                print(f"      Business Domain: {result.get('business_domain', 'Unknown')}")
                success_count += 1
                
        except Exception as e:
            print(f"   ❌ Exception during categorization: {str(e)}")
    
    print(f"\n📊 Results Summary:")
    print(f"   - Successful categorizations: {success_count}/{len(test_emails)}")
    print(f"   - Success rate: {(success_count/len(test_emails)*100):.1f}%")
    
    if success_count == len(test_emails):
        print("🎉 All tests passed! Categorization API is working correctly.")
        return True
    else:
        print("⚠️ Some tests failed. Check the error messages above.")
        return False

def test_api_key_validation():
    """Test if the API key is working by making a simple request"""
    print("\n🔑 Testing OpenAI API Key Validation")
    print("-" * 50)
    
    try:
        from core.agents.utils import get_openai_json_response
        import openai
        
        # Load config
        config_path = os.path.join(settings.BASE_DIR, 'core', 'agents', 'config.json')
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        api_key = config.get('openai_api_key')
        if not api_key:
            print("❌ No OpenAI API key found in config.json")
            return False
            
        print(f"✅ API key found: {api_key[:20]}...{api_key[-10:]}")
        
        # Initialize client
        client = openai.OpenAI(api_key=api_key)
        
        # Simple test prompt
        test_result = get_openai_json_response(
            client=client,
            prompt="Categorize this text as either 'business' or 'personal': 'Meeting tomorrow at 3pm'",
            model=config.get('model', 'gpt-3.5-turbo'),
            max_tokens=50,
            temperature=0.1
        )
        
        if test_result:
            print("✅ API key is valid and working!")
            print(f"   Test response: {test_result}")
            return True
        else:
            print("❌ API call returned no valid JSON response")
            return False
            
    except Exception as e:
        print(f"❌ API key validation failed: {str(e)}")
        return False

def main():
    """Main test function"""
    print("🚀 Starting Categorization Agent API Tests")
    print("=" * 60)
    
    # Test 1: API key validation
    api_valid = test_api_key_validation()
    
    # Test 2: Full categorization functionality
    if api_valid:
        categorization_works = test_categorization_api()
        
        if categorization_works:
            print("\n🎉 ALL TESTS PASSED!")
            print("   - OpenAI API key is working")
            print("   - Categorization agent is functioning correctly")
            print("   - Emails should now be properly categorized")
        else:
            print("\n⚠️ CATEGORIZATION TESTS FAILED!")
            print("   - API key works but categorization has issues")
    else:
        print("\n❌ API KEY TESTS FAILED!")
        print("   - Cannot proceed with categorization tests")
        print("   - Check your OpenAI API key in config.json")

if __name__ == "__main__":
    main()