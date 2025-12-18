"""
Test OpenAI API connectivity
"""
import json
import openai
from pathlib import Path

def test_openai_connection():
    try:
        # Load config
        config_path = Path("/Users/moshesmanihuruk/Downloads/SAP-Hackathon/Django/core/agents/config.json")
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        api_key = config.get('openai_api_key')
        if not api_key:
            print("❌ No OpenAI API key found in config")
            return False
        
        print(f"🔑 API Key found: {api_key[:10]}...")
        
        # Initialize client
        client = openai.OpenAI(api_key=api_key)
        
        # Test simple API call
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "user", "content": "Hello, just testing the connection. Please respond with 'Connection successful!'"}
            ],
            max_tokens=50
        )
        
        result = response.choices[0].message.content
        print(f"✅ OpenAI Response: {result}")
        return True
        
    except Exception as e:
        print(f"❌ OpenAI API Error: {e}")
        return False

if __name__ == "__main__":
    test_openai_connection()
