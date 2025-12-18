"""
Quick test script to verify the Django system is working
"""
import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def test_agent_status():
    """Test if agent system is responding"""
    try:
        response = requests.get(f"{BASE_URL}/api/agents/status/")
        print("Agent Status:", response.status_code)
        if response.status_code == 200:
            data = response.json()
            print(json.dumps(data, indent=2))
        else:
            print("Error:", response.text)
    except Exception as e:
        print(f"Failed to connect: {e}")

def test_analyze_email():
    """Test email analysis endpoint"""
    test_email = {
        "id": "test123",
        "subject": "Urgent: Board Meeting Tomorrow",
        "sender": "ceo@company.com",
        "body": "We need to discuss the quarterly results in tomorrow's board meeting. Please review the attached financial reports."
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/agents/analyze/",
            json={"email_data": test_email},
            headers={"Content-Type": "application/json"}
        )
        print("Email Analysis:", response.status_code)
        if response.status_code == 200:
            data = response.json()
            print(json.dumps(data, indent=2))
        else:
            print("Error:", response.text)
    except Exception as e:
        print(f"Failed to analyze email: {e}")

def test_categorize_email():
    """Test email categorization endpoint"""
    test_email = {
        "id": "test123",
        "subject": "Project Update - Q4 Marketing Campaign",
        "sender": "marketing@company.com",
        "body": "Here's the latest update on our Q4 marketing campaign. We've completed phase 1 and are moving to phase 2."
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/agents/categorize/",
            json={"email_data": test_email},
            headers={"Content-Type": "application/json"}
        )
        print("Email Categorization:", response.status_code)
        if response.status_code == 200:
            data = response.json()
            print(json.dumps(data, indent=2))
        else:
            print("Error:", response.text)
    except Exception as e:
        print(f"Failed to categorize email: {e}")

if __name__ == "__main__":
    print("Testing Django Email Intelligence System...")
    print("=" * 50)
    
    test_agent_status()
    print("\n" + "=" * 50)
    
    test_analyze_email()
    print("\n" + "=" * 50)
    
    test_categorize_email()
    print("\n" + "=" * 50)
    
    print("Testing completed!")
