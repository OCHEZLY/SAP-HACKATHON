# SAP Hackathon Setup Instructions

## Setting Up Credentials

This project requires several API credentials to function. Follow these steps:

### 1. OpenAI API Key
1. Copy `core/agents/config.json.template` to `core/agents/config.json`
2. Replace `your-openai-api-key-here` with your actual OpenAI API key
3. The file is gitignored and won't be committed

### 2. Google OAuth Credentials
1. Copy `credentials.json.template` to `credentials.json`
2. Add your Google OAuth credentials from the Google Cloud Console
3. This file is gitignored and won't be committed

### 3. Google OAuth Token
- The `token.pickle` file will be generated automatically when you first authenticate
- This file is also gitignored

## Important Notes
- Never commit actual credentials to the repository
- Keep your API keys and secrets secure
- Regenerate any exposed credentials immediately
