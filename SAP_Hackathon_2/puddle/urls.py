"""
URL configuration for puddle project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from core.views import (
    index, emails_view, mark_email_read, dashboard_view,
    api_get_emails, api_mark_email_read, api_email_count, api_refresh_emails,
    upload_linkedin_profile, analyze_emails_personalized, logout_gmail,
    priority_emails_view, category_emails_view
)
from core.auth_views import (
    landing_page, gmail_oauth_start, gmail_oauth_callback,
    onboarding_step_1, onboarding_step_2, onboarding_complete,
    personalization_page, learning_dashboard
)
from core.agent_views import (
    agent_status, test_agent, analyze_email, research_sender, categorize_email,
    process_email_full, batch_process_emails, get_email_categories,
    start_all_agents, stop_all_agents, system_health,
    orchestrate_initial_analysis, auto_process_new_emails, 
    refresh_email_analysis, toggle_auto_processing, get_orchestrator_progress
)
from django.conf import settings 
from django.conf.urls.static import static 

urlpatterns = [
    # Main app routes (restored to original)
    path('', index, name='index'), 
    path('emails/', emails_view, name='emails'),
    path('priority-emails/', priority_emails_view, name='priority_emails'),
    path('category-emails/', category_emails_view, name='category_emails'),
    path('dashboard/', dashboard_view, name='dashboard'),
    path('mark-read/', mark_email_read, name='mark_read'),
    
    # Optional onboarding features (accessible but not required)
    path('personalization/', personalization_page, name='personalization'),
    path('learning-dashboard/', learning_dashboard, name='learning_dashboard'),
    
    # Gmail API endpoints
    path('api/emails/', api_get_emails, name='api_get_emails'),
    path('api/emails/mark-read/', api_mark_email_read, name='api_mark_email_read'),
    path('api/emails/count/', api_email_count, name='api_email_count'),
    path('api/emails/refresh/', api_refresh_emails, name='api_refresh_emails'),
    
    # Agent API endpoints
    path('api/agents/status/', agent_status, name='agent_status'),
    path('api/agents/test/', test_agent, name='test_agent'),
    path('api/agents/analyze/', analyze_email, name='analyze_email'),
    path('api/agents/research/', research_sender, name='research_sender'),
    path('api/agents/categorize/', categorize_email, name='categorize_email'),
    path('api/agents/process/', process_email_full, name='process_email_full'),
    path('api/agents/batch-process/', batch_process_emails, name='batch_process_emails'),
    path('api/agents/categories/', get_email_categories, name='get_email_categories'),
    path('api/agents/start/', start_all_agents, name='start_all_agents'),
    path('api/agents/stop/', stop_all_agents, name='stop_all_agents'),
    path('api/system/health/', system_health, name='system_health'),
    
    # Orchestrator API endpoints
    path('api/orchestrator/initial-analysis/', orchestrate_initial_analysis, name='orchestrate_initial_analysis'),
    path('api/orchestrator/auto-process/', auto_process_new_emails, name='auto_process_new_emails'),
    path('api/orchestrator/refresh/', refresh_email_analysis, name='refresh_email_analysis'),
    path('api/orchestrator/toggle-auto/', toggle_auto_processing, name='toggle_auto_processing'),
    path('api/orchestrator/progress/', get_orchestrator_progress, name='get_orchestrator_progress'),
    
    # Gmail OAuth endpoints
    path('auth/gmail/start/', gmail_oauth_start, name='gmail_oauth_initiate'),
    path('auth/gmail/callback/', gmail_oauth_callback, name='gmail_oauth_callback'),
    
    # LinkedIn integration endpoints
    path('api/linkedin/upload/', upload_linkedin_profile, name='upload_linkedin_profile'),
    path('api/emails/analyze-personalized/', analyze_emails_personalized, name='analyze_emails_personalized'),
    
    # Gmail logout endpoint
    path('api/gmail/logout/', logout_gmail, name='logout_gmail'),
    
    path('admin/', admin.site.urls),
] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
