"""
Agent API Views for Django integration
"""

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
import json
from datetime import datetime

try:
    from .agents.manager import agent_manager
except ImportError:
    agent_manager = None
    print("⚠️ Agent manager not available")

@csrf_exempt
@require_http_methods(["GET"])
def agent_status(request):
    """Get status of all agents"""
    if not agent_manager:
        return JsonResponse({
            'error': 'Agent system not available',
            'timestamp': datetime.now().isoformat()
        }, status=503)
    
    try:
        status = agent_manager.get_agent_status()
        return JsonResponse(status)
    except Exception as e:
        return JsonResponse({
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def test_agent(request):
    """Test a specific agent"""
    if not agent_manager:
        return JsonResponse({'error': 'Agent system not available'}, status=503)
    
    try:
        data = json.loads(request.body)
        agent_id = data.get('agent_id', 'all')
        
        if agent_id == 'all':
            result = agent_manager.test_all_agents()
        else:
            result = agent_manager.test_agent(agent_id)
        
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def analyze_email(request):
    """Analyze email using Agent 1"""
    if not agent_manager:
        return JsonResponse({'error': 'Agent system not available'}, status=503)
    
    try:
        data = json.loads(request.body)
        email_data = data.get('email_data', {})
        
        result = agent_manager.analyze_email(email_data)
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def research_sender(request):
    """Research sender using Agent 2"""
    if not agent_manager:
        return JsonResponse({'error': 'Agent system not available'}, status=503)
    
    try:
        data = json.loads(request.body)
        sender_email = data.get('sender_email', '')
        sender_name = data.get('sender_name', None)
        
        result = agent_manager.research_sender(sender_email, sender_name)
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def categorize_email(request):
    """Categorize email using Agent 4"""
    if not agent_manager:
        return JsonResponse({'error': 'Agent system not available'}, status=503)
    
    try:
        data = json.loads(request.body)
        email_data = data.get('email_data', {})
        
        result = agent_manager.categorize_email(email_data)
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def process_email_full(request):
    """Process email through all agents"""
    if not agent_manager:
        return JsonResponse({'error': 'Agent system not available'}, status=503)
    
    try:
        data = json.loads(request.body)
        email_data = data.get('email_data', {})
        
        result = agent_manager.process_email_full(email_data)
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def batch_process_emails(request):
    """Process multiple emails through all agents"""
    if not agent_manager:
        return JsonResponse({'error': 'Agent system not available'}, status=503)
    
    try:
        data = json.loads(request.body)
        emails = data.get('emails', [])
        
        results = agent_manager.batch_process_emails(emails)
        return JsonResponse({
            'results': results,
            'processed_count': len(results),
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def get_email_categories(request):
    """Get available email categories"""
    if not agent_manager:
        return JsonResponse({'error': 'Agent system not available'}, status=503)
    
    try:
        categories = agent_manager.get_email_categories()
        return JsonResponse({
            'categories': categories,
            'count': len(categories),
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def start_all_agents(request):
    """Start all agents"""
    if not agent_manager:
        return JsonResponse({'error': 'Agent system not available'}, status=503)
    
    try:
        result = agent_manager.start_all_agents()
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def stop_all_agents(request):
    """Stop all agents"""
    if not agent_manager:
        return JsonResponse({'error': 'Agent system not available'}, status=503)
    
    try:
        result = agent_manager.stop_all_agents()
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def system_health(request):
    """Get system health status"""
    if not agent_manager:
        return JsonResponse({
            'overall_status': 'critical',
            'error': 'Agent system not available',
            'timestamp': datetime.now().isoformat()
        }, status=503)
    
    try:
        health = agent_manager.get_system_health()
        return JsonResponse(health)
    except Exception as e:
        return JsonResponse({
            'overall_status': 'critical',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }, status=500)

# Orchestrator API endpoints
@csrf_exempt
@require_http_methods(["POST"])
def orchestrate_initial_analysis(request):
    """Trigger initial email analysis through orchestrator"""
    if not agent_manager:
        return JsonResponse({'error': 'Agent system not available'}, status=503)
    
    try:
        result = agent_manager.orchestrate_initial_analysis()
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def auto_process_new_emails(request):
    """Process new emails automatically"""
    if not agent_manager:
        return JsonResponse({'error': 'Agent system not available'}, status=503)
    
    try:
        result = agent_manager.process_new_emails_automatically()
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def refresh_email_analysis(request):
    """Manually refresh email analysis"""
    if not agent_manager:
        return JsonResponse({'error': 'Agent system not available'}, status=503)
    
    try:
        result = agent_manager.refresh_email_analysis()
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def toggle_auto_processing(request):
    """Toggle automatic email processing"""
    if not agent_manager:
        return JsonResponse({'error': 'Agent system not available'}, status=503)
    
    try:
        data = json.loads(request.body)
        enabled = data.get('enabled', True)
        
        result = agent_manager.toggle_auto_processing(enabled)
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def get_orchestrator_progress(request):
    """Get current orchestrator processing progress and status"""
    if not agent_manager:
        return JsonResponse({'error': 'Agent system not available'}, status=503)
    
    try:
        # Get progress from orchestrator
        progress = agent_manager.get_orchestrator_progress()
        
        # Add timestamp for real-time updates
        progress['timestamp'] = datetime.now().isoformat()
        
        return JsonResponse(progress)
    except Exception as e:
        return JsonResponse({
            'error': str(e),
            'timestamp': datetime.now().isoformat(),
            'status': 'error'
        }, status=500)
