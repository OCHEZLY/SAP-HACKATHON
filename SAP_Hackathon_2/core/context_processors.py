from .models import UserProfile
import os
from django.conf import settings

def auth_context(request):
    """
    Context processor to provide authentication status to all templates
    """
    context = {
        'user_authenticated': False,
        'gmail_authenticated': False,
    }
    
    # First check if token.pickle exists (primary authentication method)
    token_path = os.path.join(settings.BASE_DIR, 'token.pickle')
    token_exists = os.path.exists(token_path)
    
    # Check if user is authenticated
    if hasattr(request, 'user') and request.user.is_authenticated:
        context['user_authenticated'] = True
        
        # Check if user has Gmail authentication in database
        try:
            profile = UserProfile.objects.get(user=request.user)
            # Use both database status and token file existence
            context['gmail_authenticated'] = profile.gmail_authenticated and token_exists
            
            # If token doesn't exist but database says authenticated, update database
            if profile.gmail_authenticated and not token_exists:
                profile.gmail_authenticated = False
                profile.save()
                context['gmail_authenticated'] = False
                
        except UserProfile.DoesNotExist:
            # If no profile exists, only rely on token file
            context['gmail_authenticated'] = token_exists
    else:
        # For anonymous users, check if token.pickle exists
        context['gmail_authenticated'] = token_exists
    
    return context