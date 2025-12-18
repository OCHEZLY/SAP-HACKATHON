#!/usr/bin/env bash

# Django + AI Agents Startup Script
# This script runs the integrated Django system with AI agents

cd "/Users/moshesmanihuruk/Downloads/SAP-Hackathon/Django"

echo "🚀 Starting Django with AI Agent Integration..."
echo "📁 Working directory: $(pwd)"

# Set up environment
export PYTHONPATH="./venv/lib/python3.13/site-packages:."
export DJANGO_SETTINGS_MODULE="puddle.settings"

# Check if Django is available
echo "🔍 Testing Django availability..."
PYTHONPATH="./venv/lib/python3.13/site-packages:." python3 -c "import django; print('✅ Django version:', django.get_version())" || {
    echo "❌ Django not available"
    exit 1
}

# Test AI Agents
echo "🤖 Testing AI Agents..."
PYTHONPATH="./venv/lib/python3.13/site-packages:." python3 test_integration.py | grep "ALL TESTS PASSED" && echo "✅ AI Agents ready" || echo "⚠️ AI Agents have warnings (OpenAI key needed)"

echo ""
echo "🌐 Starting Django server on http://localhost:8000"
echo "📊 Dashboard: http://localhost:8000/dashboard/"
echo "📧 Emails: http://localhost:8000/emails/"
echo "🛠️ Admin: http://localhost:8000/admin/"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Run the Django server
PYTHONPATH="./venv/lib/python3.13/site-packages:." python3 manage.py runserver 8000
