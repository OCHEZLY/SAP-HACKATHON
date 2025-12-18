"""
Authentication middleware and decorators for Sortify onboarding flow
"""
from django.shortcuts import redirect
from django.contrib.auth.decorators import login_required
from functools import wraps
from .models import UserProfile

def onboarding_required(view_func):
    """
    Decorator that ensures user has completed onboarding before accessing a view
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        try:
            profile = UserProfile.objects.get(user=request.user)
            if not profile.gmail_authenticated:
                return redirect('gmail_oauth_start')
            if not profile.onboarding_completed:
                return redirect('onboarding_step_1')
            return view_func(request, *args, **kwargs)
        except UserProfile.DoesNotExist:
            # Create profile and redirect to onboarding
            UserProfile.objects.create(user=request.user)
            return redirect('onboarding_step_1')
    return _wrapped_view

def gmail_auth_required(view_func):
    """
    Decorator that ensures user has Gmail authentication
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        try:
            profile = UserProfile.objects.get(user=request.user)
            if not profile.gmail_authenticated:
                return redirect('gmail_oauth_start')
            return view_func(request, *args, **kwargs)
        except UserProfile.DoesNotExist:
            return redirect('landing_page')
    return _wrapped_view