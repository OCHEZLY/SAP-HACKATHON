"""
Authentication and onboarding views for Sortify
"""
import os
import pickle
from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import json
import datetime

from .models import UserProfile, LinkedInProfile, UserPreferences
from .agents.linkedin_analyzer import LinkedInProfileAnalyzer

# Allow insecure transport for development (OAuth over HTTP)
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

# Gmail OAuth scopes
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']

def landing_page(request):
    """Landing page - entry point for all users"""
    if request.user.is_authenticated:
        try:
            profile = UserProfile.objects.get(user=request.user)
            if profile.onboarding_completed:
                return redirect('dashboard')
            else:
                return redirect('onboarding_step_1')
        except UserProfile.DoesNotExist:
            # Create profile if it doesn't exist
            UserProfile.objects.create(user=request.user)
            return redirect('onboarding_step_1')
    
    return render(request, 'core/landing.html')

def gmail_oauth_start(request):
    """Start Gmail OAuth flow"""
    try:
        if not os.path.exists('credentials.json'):
            print("OAuth start error: credentials.json not found")
            return JsonResponse({'error': 'Gmail credentials not configured'}, status=500)
        
        flow = InstalledAppFlow.from_client_secrets_file(
            'credentials.json', SCOPES)
        
        # Use localhost for development
        flow.redirect_uri = 'http://localhost:8000/auth/gmail/callback/'
        
        authorization_url, state = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true'
        )
        
        print(f"Redirecting to authorization URL: {authorization_url}")
        return redirect(authorization_url)
        
    except Exception as e:
        import traceback
        print(f"OAuth start error: {e}")
        print(f"Full traceback: {traceback.format_exc()}")
        return JsonResponse({'error': f'OAuth start failed: {str(e)}'}, status=500)

def gmail_oauth_callback(request):
    """Handle Gmail OAuth callback"""
    # Get the authorization code from the callback URL
    auth_code = request.GET.get('code')
    error = request.GET.get('error')
    
    if error:
        return JsonResponse({'error': f'OAuth error: {error}'}, status=400)
    
    if not auth_code:
        return JsonResponse({'error': 'No authorization code received'}, status=400)
    
    try:
        # Check if credentials.json exists
        if not os.path.exists('credentials.json'):
            print("OAuth callback error: credentials.json not found")
            return JsonResponse({'error': 'Gmail credentials not configured'}, status=500)
        
        flow = InstalledAppFlow.from_client_secrets_file(
            'credentials.json', SCOPES)
        flow.redirect_uri = 'http://localhost:8000/auth/gmail/callback/'
        
        # Get authorization code from callback
        authorization_response = request.build_absolute_uri()
        print(f"Authorization response URL: {authorization_response}")
        
        flow.fetch_token(authorization_response=authorization_response)
        
        # Save credentials
        creds = flow.credentials
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)
        
        # Create or get user (for simplicity, using email as username)
        service = build('gmail', 'v1', credentials=creds)
        profile = service.users().getProfile(userId='me').execute()
        email_address = profile['emailAddress']
        
        # Create or get user
        user, created = User.objects.get_or_create(
            username=email_address,
            defaults={'email': email_address}
        )
        
        # Login the user
        login(request, user)
        
        # Update or create user profile
        profile_obj, created = UserProfile.objects.get_or_create(user=user)
        profile_obj.gmail_authenticated = True
        profile_obj.save()
        
        # Instead of redirecting to onboarding, redirect to emails page
        return redirect('emails')
        
    except Exception as e:
        import traceback
        print(f"OAuth callback error: {e}")
        print(f"Full traceback: {traceback.format_exc()}")
        return JsonResponse({'error': f'OAuth authentication failed: {str(e)}'}, status=500)

@login_required
def onboarding_step_1(request):
    """Onboarding Step 1: LinkedIn Profile Upload (Optional)"""
    try:
        profile = UserProfile.objects.get(user=request.user)
        linkedin_profile, created = LinkedInProfile.objects.get_or_create(user=request.user)
        
        if request.method == 'POST':
            action = request.POST.get('action')
            
            if action == 'upload' and 'linkedin_pdf' in request.FILES:
                # Handle LinkedIn PDF upload
                pdf_file = request.FILES['linkedin_pdf']
                
                # Save the file
                linkedin_profile.pdf_file = pdf_file
                linkedin_profile.uploaded_at = datetime.datetime.now()
                linkedin_profile.save()
                
                # Analyze the LinkedIn profile
                try:
                    import tempfile
                    import os
                    
                    # Create a temporary file for analysis
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_file:
                        # Write the uploaded file content to temporary file
                        for chunk in pdf_file.chunks():
                            temp_file.write(chunk)
                        temp_file_path = temp_file.name
                    
                    try:
                        analyzer = LinkedInProfileAnalyzer()
                        analysis_result = analyzer.analyze_linkedin_profile(temp_file_path)
                        # Convert to JSON serializable format
                        import json
                        linkedin_profile.analysis_data = json.loads(json.dumps(analysis_result, default=str))
                        linkedin_profile.analyzed_at = datetime.datetime.now()
                        linkedin_profile.save()
                        
                        profile.linkedin_profile_uploaded = True
                        profile.save()
                        
                        return JsonResponse({
                            'success': True, 
                            'message': 'LinkedIn profile uploaded and analyzed successfully'
                        })
                    finally:
                        # Clean up temporary file
                        if os.path.exists(temp_file_path):
                            os.unlink(temp_file_path)
                except Exception as e:
                    return JsonResponse({
                        'success': False, 
                        'error': f'Error analyzing LinkedIn profile: {str(e)}'
                    })
            
            elif action == 'skip':
                return redirect('onboarding_step_2')
            
            elif action == 'next':
                return redirect('onboarding_step_2')
        
        context = {
            'profile': profile,
            'linkedin_profile': linkedin_profile,
            'step': 1,
            'total_steps': 3
        }
        return render(request, 'core/onboarding_step1.html', context)
        
    except UserProfile.DoesNotExist:
        return redirect('landing_page')

@login_required
def onboarding_step_2(request):
    """Onboarding Step 2: Personal Preferences (Optional)"""
    try:
        profile = UserProfile.objects.get(user=request.user)
        preferences, created = UserPreferences.objects.get_or_create(user=request.user)
        
        if request.method == 'POST':
            action = request.POST.get('action')
            
            if action == 'save':
                # Save preferences
                preferences.priority_keywords = request.POST.get('priority_keywords', '')
                preferences.work_domains = request.POST.get('work_domains', '')
                preferences.important_contacts = request.POST.get('important_contacts', '')
                preferences.timezone = request.POST.get('timezone', 'UTC')
                preferences.save()
                
                profile.preferences_set = True
                profile.save()
                
                return JsonResponse({
                    'success': True, 
                    'message': 'Preferences saved successfully'
                })
            
            elif action == 'skip':
                return redirect('onboarding_complete')
            
            elif action == 'next':
                return redirect('onboarding_complete')
        
        context = {
            'profile': profile,
            'preferences': preferences,
            'step': 2,
            'total_steps': 3
        }
        return render(request, 'core/onboarding_step2.html', context)
        
    except UserProfile.DoesNotExist:
        return redirect('landing_page')

@login_required
def onboarding_complete(request):
    """Complete onboarding and redirect to dashboard"""
    try:
        profile = UserProfile.objects.get(user=request.user)
        profile.onboarding_completed = True
        profile.save()
        
        return redirect('dashboard')
        
    except UserProfile.DoesNotExist:
        return redirect('landing_page')

def personalization_page(request):
    """Persistent personalization page accessible from dashboard"""
    # Create a simple session-based user system for now
    if not request.user.is_authenticated:
        # Create anonymous user profile using session
        user, created = User.objects.get_or_create(
            username='anonymous_user',
            defaults={'email': 'anonymous@sortify.local'}
        )
    else:
        user = request.user
    
    try:
        profile, created = UserProfile.objects.get_or_create(user=user)
        linkedin_profile, created = LinkedInProfile.objects.get_or_create(user=user)
        preferences, created = UserPreferences.objects.get_or_create(user=user)
        
        if request.method == 'POST':
            action = request.POST.get('action')
            
            if action == 'upload_linkedin' and 'linkedin_pdf' in request.FILES:
                # Handle LinkedIn PDF upload
                pdf_file = request.FILES['linkedin_pdf']
                
                linkedin_profile.pdf_file = pdf_file
                linkedin_profile.uploaded_at = datetime.datetime.now()
                linkedin_profile.save()
                
                # Analyze the LinkedIn profile
                try:
                    import tempfile
                    import os
                    
                    # Create a temporary file for analysis
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_file:
                        # Write the uploaded file content to temporary file
                        for chunk in pdf_file.chunks():
                            temp_file.write(chunk)
                        temp_file_path = temp_file.name
                    
                    try:
                        analyzer = LinkedInProfileAnalyzer()
                        # Open the temporary file for analysis
                        with open(temp_file_path, 'rb') as temp_pdf_file:
                            analysis_result = analyzer.analyze_linkedin_profile(temp_pdf_file)
                        # Convert to JSON serializable format
                        import json
                        linkedin_profile.analysis_data = json.loads(json.dumps(analysis_result, default=str))
                        linkedin_profile.analyzed_at = datetime.datetime.now()
                        linkedin_profile.save()
                        
                        profile.linkedin_profile_uploaded = True
                        profile.save()
                        
                        return JsonResponse({
                            'success': True, 
                            'message': 'LinkedIn profile updated and analyzed successfully'
                        })
                    finally:
                        # Clean up temporary file
                        if os.path.exists(temp_file_path):
                            os.unlink(temp_file_path)
                except Exception as e:
                    return JsonResponse({
                        'success': False, 
                        'error': f'Error analyzing LinkedIn profile: {str(e)}'
                    })
            
            elif action == 'save_preferences':
                # Save preferences
                preferences.priority_keywords = request.POST.get('priority_keywords', '')
                preferences.work_domains = request.POST.get('work_domains', '')
                preferences.important_contacts = request.POST.get('important_contacts', '')
                preferences.timezone = request.POST.get('timezone', 'UTC')
                preferences.save()
                
                profile.preferences_set = True
                profile.save()
                
                return JsonResponse({
                    'success': True, 
                    'message': 'Preferences updated successfully'
                })
        
        context = {
            'profile': profile,
            'linkedin_profile': linkedin_profile,
            'preferences': preferences,
        }
        return render(request, 'core/personalization.html', context)
        
    except Exception as e:
        # If there's any error, create default objects
        profile = UserProfile.objects.create(user=user)
        linkedin_profile = LinkedInProfile.objects.create(user=user)
        preferences = UserPreferences.objects.create(user=user)
        
        context = {
            'profile': profile,
            'linkedin_profile': linkedin_profile,
            'preferences': preferences,
        }
        return render(request, 'core/personalization.html', context)


def learning_dashboard(request):
    """Learning dashboard page - displays AI-powered skill gap analysis and learning recommendations"""
    try:
        # Create a simple session-based user system for now
        if not request.user.is_authenticated:
            # Create anonymous user profile using session
            user, created = User.objects.get_or_create(
                username='anonymous_user',
                defaults={'email': 'anonymous@sortify.local'}
            )
        else:
            user = request.user
        
        # Get or create user profile and LinkedIn profile
        profile, created = UserProfile.objects.get_or_create(user=user)
        linkedin_profile, created = LinkedInProfile.objects.get_or_create(user=user)
        
        context = {
            'profile': profile,
            'linkedin_profile': linkedin_profile,
        }
        
        return render(request, 'core/learning_dashboard.html', context)
        
    except Exception as e:
        # If there's any error, create default objects and redirect
        print(f"Error in learning dashboard: {e}")
        # Create/get anonymous user for fallback
        user, created = User.objects.get_or_create(
            username='anonymous_user',
            defaults={'email': 'anonymous@sortify.local'}
        )
        profile = UserProfile.objects.create(user=user)
        linkedin_profile = LinkedInProfile.objects.create(user=user)
        
        context = {
            'profile': profile,
            'linkedin_profile': linkedin_profile,
        }
        return render(request, 'core/learning_dashboard.html', context)