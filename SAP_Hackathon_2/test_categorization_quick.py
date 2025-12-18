#!/usr/bin/env python3
"""Quick test for categorization agent OpenAI API connection"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from core.agents.agent4_categorization import EmailCategorizationAgent

def main():
    print("Testing Email Categorization Agent OpenAI API...")
    
    # Create agent
    agent = EmailCategorizationAgent()
    
    # Test email
    test_email = {
        'id': 'test123',
        'subject': 'Meeting Tomorrow - Project Update',
        'sender': 'john.doe@company.com',
        'body': 'Hi team, we need to discuss the project status tomorrow at 2 PM. Please prepare your updates.'
    }
    
    print("Testing with sample email:")
    print(f"Subject: {test_email['subject']}")
    print(f"Sender: {test_email['sender']}")
    
    # Test categorization
    try:
        result = agent.categorize_email(test_email)
        print("\n✅ Categorization successful!")
        print(f"Category: {result.get('category', 'None')}")
        print(f"Confidence: {result.get('confidence', 0)}")
        print(f"Status: {result.get('status', 'unknown')}")
        
        if 'error' in result:
            print(f"⚠️ Error in result: {result['error']}")
            
    except Exception as e:
        print(f"❌ Categorization failed: {e}")

if __name__ == "__main__":
    main()