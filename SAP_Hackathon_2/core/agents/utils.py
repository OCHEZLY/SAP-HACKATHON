"""
Utility functions for AI agent operations
"""

import json
import re
from typing import Dict, Any, Optional

def clean_and_parse_json(raw_content: str) -> Optional[Dict[Any, Any]]:
    """
    Clean and parse JSON from OpenAI responses that may be wrapped in markdown code blocks
    
    Args:
        raw_content: Raw response content from OpenAI
        
    Returns:
        Parsed JSON dictionary or None if parsing fails
    """
    if not raw_content:
        return None
    
    try:
        # First, try direct JSON parsing
        return json.loads(raw_content)
    except json.JSONDecodeError:
        pass
    
    try:
        # Remove markdown code block wrapper if present
        cleaned_content = raw_content.strip()
        
        # Remove ```json and ``` markers
        if cleaned_content.startswith('```json'):
            cleaned_content = cleaned_content[7:]  # Remove ```json
        elif cleaned_content.startswith('```'):
            cleaned_content = cleaned_content[3:]   # Remove ```
        
        if cleaned_content.endswith('```'):
            cleaned_content = cleaned_content[:-3]  # Remove trailing ```
        
        cleaned_content = cleaned_content.strip()
        
        # Try parsing the cleaned content
        return json.loads(cleaned_content)
        
    except json.JSONDecodeError:
        pass
    
    try:
        # Last resort: extract JSON using regex
        json_pattern = r'\{.*\}'
        json_match = re.search(json_pattern, raw_content, re.DOTALL)
        
        if json_match:
            json_str = json_match.group()
            return json.loads(json_str)
            
    except json.JSONDecodeError:
        pass
    
    try:
        # Handle case where response might start with explanation text
        lines = raw_content.strip().split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('{') and line.endswith('}'):
                return json.loads(line)
    except json.JSONDecodeError:
        pass
    
    # Try to parse dash-style or plain key-value lists into JSON
    try:
        json_obj = {}
        lines = raw_content.strip().split('\n')
        for line in lines:
            line = line.strip()
            # Handle dash-style lists: "- key: value"
            if line.startswith('- ') and ':' in line:
                key_value = line[2:].split(':', 1)
                if len(key_value) == 2:
                    key = key_value[0].strip()
                    value = key_value[1].strip()
                    # Try to parse value as appropriate type
                    if value.lower() in ['true', 'false']:
                        json_obj[key] = value.lower() == 'true'
                    elif value.replace('.', '').replace('-', '').isdigit():
                        json_obj[key] = float(value) if '.' in value else int(value)
                    elif value.startswith('[') and value.endswith(']'):
                        # Simple list parsing
                        json_obj[key] = [item.strip().strip('"\'') for item in value[1:-1].split(',') if item.strip()]
                    else:
                        json_obj[key] = value.strip('"\'')
            # Handle plain key-value: "key: value"
            elif ':' in line and not line.startswith('{') and not line.startswith('}'):
                key_value = line.split(':', 1)
                if len(key_value) == 2:
                    key = key_value[0].strip()
                    value = key_value[1].strip()
                    # Try to parse value as appropriate type
                    if value.lower() in ['true', 'false']:
                        json_obj[key] = value.lower() == 'true'
                    elif value.replace('.', '').replace('-', '').isdigit():
                        json_obj[key] = float(value) if '.' in value else int(value)
                    elif value.startswith('[') and value.endswith(']'):
                        # Simple list parsing
                        json_obj[key] = [item.strip().strip('"\'') for item in value[1:-1].split(',') if item.strip()]
                    else:
                        json_obj[key] = value.strip('"\'')
        
        if json_obj:
            return json_obj
    except Exception as e:
        print(f"Failed to parse key-value format: {e}")
        pass
    
    # If all parsing attempts fail
    print(f"Failed to parse JSON from: {raw_content[:200]}...")
    return None

def safe_openai_request(client, **kwargs) -> Optional[str]:
    """
    Make a safe OpenAI API request with error handling
    
    Args:
        client: OpenAI client instance
        **kwargs: Arguments to pass to the chat.completions.create method
        
    Returns:
        Response content string or None if request fails
    """
    try:
        response = client.chat.completions.create(**kwargs)
        
        if response and response.choices and len(response.choices) > 0:
            return response.choices[0].message.content
        else:
            print("No response content from OpenAI API")
            return None
            
    except Exception as e:
        print(f"OpenAI API request failed: {e}")
        return None

def get_openai_json_response(client, prompt: str, model: str = "gpt-3.5-turbo", 
                           max_tokens: int = 800, temperature: float = 0.2) -> Optional[Dict[Any, Any]]:
    """
    Get and parse JSON response from OpenAI API
    
    Args:
        client: OpenAI client instance
        prompt: The prompt to send
        model: Model to use
        max_tokens: Maximum tokens for response
        temperature: Temperature for response generation
        
    Returns:
        Parsed JSON dictionary or None if request/parsing fails
    """
    
    # Make the API request
    raw_response = safe_openai_request(
        client,
        model=model,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=max_tokens,
        temperature=temperature
    )
    
    if not raw_response:
        return None
    
    # Clean and parse the JSON
    return clean_and_parse_json(raw_response)