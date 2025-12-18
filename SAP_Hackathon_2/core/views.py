from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
import pickle
import os
import os.path
import base64
import email
import re
import json
from bs4 import BeautifulSoup
from django.conf import settings
from .models import Email
from .forms import LinkedInUploadForm
from .decorators import onboarding_required, gmail_auth_required

# Allow insecure transport for development (OAuth over HTTP)
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

# Define the SCOPES - Updated to include modify access for marking as read
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']

def get_gmail_service():
    """Get authenticated Gmail service"""
    creds = None
    token_path = os.path.join(settings.BASE_DIR, 'token.pickle')
    credentials_path = os.path.join(settings.BASE_DIR, 'credentials.json')
    
    if os.path.exists(token_path):
        with open(token_path, 'rb') as token:
            creds = pickle.load(token)

    # If credentials are not available or are invalid, ask the user to log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(credentials_path):
                return None  # Return None if no credentials file
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)

        # Save the access token in token.pickle file for the next run
        with open(token_path, 'wb') as token:
            pickle.dump(creds, token)

    try:
        # Connect to the Gmail API
        service = build('gmail', 'v1', credentials=creds)
        return service
    except Exception as e:
        print(f"Error creating Gmail service: {e}")
        return None

def parse_email_message(msg_data):
    """Parse Gmail API message data into email dictionary"""
    try:
        payload = msg_data['payload']
        headers = payload['headers']

        # Initialize variables
        subject = "No Subject"
        sender = "Unknown Sender"
        date = ""

        # Look for Subject, Sender Email, and Date in the headers
        for d in headers:
            if d['name'] == 'Subject':
                subject = d['value']
            elif d['name'] == 'From':
                sender = d['value']
            elif d['name'] == 'Date':
                date = d['value']
        
        try:
            # Try multipart message first
            if 'parts' in payload and payload['parts']:
                parts = payload['parts'][0]
                data = parts['body']['data']
            else:
                # Single part message
                data = payload['body']['data']
            
            # Decode the data
            data = data.replace("-", "+").replace("_", "/")
            decoded_data = base64.b64decode(data)

            # Parse with BeautifulSoup
            soup = BeautifulSoup(decoded_data, "html.parser")
            body = soup.get_text()
            
            # Clean up the text using our cleaning function
            body = clean_email_text(body)

        except Exception as decode_error:
            body = "Could not decode message body"

        return {
            'subject': subject,
            'sender': sender,
            'date': date,
            'body': body,
            'id': msg_data['id'],
            'is_unread': True
        }
    except Exception as e:
        print(f"Error parsing email message: {e}")
        return None

def clean_email_text(text):
    """Clean and normalize email text"""
    if not text:
        return "No content available"
    
    # Remove multiple spaces, tabs, and newlines
    text = re.sub(r'\s+', ' ', text)
    
    # Remove excessive line breaks
    text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
    
    # Strip leading/trailing whitespace
    text = text.strip()
    
    # Limit length for display
    if len(text) > 1000:
        text = text[:1000] + "..."
    
    return text

def is_likely_spam(email_data):
    """
    Additional spam detection using common spam indicators
    Returns True if email is likely spam and should be filtered out
    """
    subject = email_data.get('subject', '').lower()
    sender = email_data.get('sender', '').lower()
    body = email_data.get('body', '').lower()
    
    # Common spam keywords in subject
    spam_keywords = [
        'viagra', 'cialis', 'lottery', 'winner', 'congratulations',
        'free money', 'cash prize', 'urgent', 'act now', 'limited time',
        'click here', 'make money', 'work from home', 'get rich',
        'nigerian prince', 'inheritance', 'million dollars',
        'phishing', 'verify account', 'suspended account',
        'cryptocurrency', 'bitcoin', 'investment opportunity',
        'weight loss', 'lose weight', 'miracle cure'
    ]
    
    # Check for excessive promotional language
    promotional_phrases = [
        'buy now', 'order today', 'call now', 'dont miss out',
        'once in a lifetime', 'amazing deal', 'incredible offer',
        'unsubscribe', '100% free', 'no obligation'
    ]
    
    # Check for suspicious sender patterns
    suspicious_senders = [
        'noreply@', 'no-reply@', 'donotreply@',
        'notification@', 'alert@', 'security@'
    ]
    
    # Spam indicators count
    spam_score = 0
    
    # Check subject for spam keywords
    for keyword in spam_keywords:
        if keyword in subject:
            spam_score += 2
    
    # Check body for spam keywords
    for keyword in spam_keywords:
        if keyword in body:
            spam_score += 1
    
    # Check for promotional language
    for phrase in promotional_phrases:
        if phrase in subject or phrase in body:
            spam_score += 1
    
    # Check sender patterns (but be careful not to filter legitimate notifications)
    for pattern in suspicious_senders:
        if pattern in sender and 'paypal' not in sender and 'amazon' not in sender and 'google' not in sender:
            spam_score += 1
    
    # Check for excessive capital letters
    if subject.count(subject.upper()) > len(subject) * 0.3:
        spam_score += 1
    
    # Check for excessive exclamation marks
    if subject.count('!') > 2:
        spam_score += 1
    
    # Return True if spam score is high enough
    return spam_score >= 3

def index(request):
    return render(request, 'core/index.html')

def mark_as_read(service, message_id):
    """Mark a specific email as read"""
    try:
        # Remove the UNREAD label to mark as read
        service.users().messages().modify(
            userId='me',
            id=message_id,
            body={'removeLabelIds': ['UNREAD']}
        ).execute()
        return True
    except Exception as e:
        print(f"Error marking message {message_id} as read: {e}")
        return False

def store_email_in_db(email_data):
    """Store email in Django database"""
    try:
        email_obj, created = Email.objects.get_or_create(
            gmail_id=email_data['id'],
            defaults={
                'subject': email_data['subject'],
                'sender': email_data['sender'],
                'date': email_data['date'],
                'body': email_data['body'],
                'is_unread': True
            }
        )
        if created:
            print(f"Stored new email in DB: {email_data['subject']}")
        return email_obj
    except Exception as e:
        print(f"Error storing email in DB: {e}")
        return None

def get_emails():
    """Fetch only unread emails from Gmail API and store them in database"""
    # Variable creds will store the user access token.
    creds = None

    # The file token.pickle contains the user access token.
    token_path = os.path.join(settings.BASE_DIR, 'token.pickle')
    credentials_path = os.path.join(settings.BASE_DIR, 'credentials.json')
    
    if os.path.exists(token_path):
        with open(token_path, 'rb') as token:
            creds = pickle.load(token)

    # If credentials are not available or are invalid, ask the user to log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(credentials_path):
                return []  # Return empty list if no credentials file
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)

        # Save the access token in token.pickle file for the next run
        with open(token_path, 'wb') as token:
            pickle.dump(creds, token)

    try:
        # Connect to the Gmail API
        service = build('gmail', 'v1', credentials=creds)

        # Request only UNREAD messages using label filter, EXCLUDING SPAM and TRASH
        result = service.users().messages().list(
            maxResults=25, 
            userId='me',
            labelIds=['UNREAD'],  # Only get unread emails
            q='-in:spam -in:trash'  # Exclude spam and trash explicitly
        ).execute()
        messages = result.get('messages', [])

        if not messages:
            print("No unread emails found")
            return []

        emails = []
        
        # iterate through all the unread messages
        for msg in messages:
            try:
                # Get the message from its id
                txt = service.users().messages().get(userId='me', id=msg['id']).execute()
                
                # Get value of 'payload' from dictionary 'txt'
                payload = txt['payload']
                headers = payload['headers']

                # Initialize variables
                subject = "No Subject"
                sender = "Unknown Sender"
                date = ""

                # Look for Subject, Sender Email, and Date in the headers
                for d in headers:
                    if d['name'] == 'Subject':
                        subject = d['value']
                    elif d['name'] == 'From':
                        sender = d['value']
                    elif d['name'] == 'Date':
                        date = d['value']
                
                try:
                    # Try multipart message first
                    if 'parts' in payload and payload['parts']:
                        parts = payload['parts'][0]
                        data = parts['body']['data']
                    else:
                        # Single part message
                        data = payload['body']['data']
                    
                    # Decode the data
                    data = data.replace("-", "+").replace("_", "/")
                    decoded_data = base64.b64decode(data)

                    # Parse with BeautifulSoup
                    soup = BeautifulSoup(decoded_data, "html.parser")
                    body = soup.get_text()
                    
                    # Clean up the text using our cleaning function
                    body = clean_email_text(body)

                except Exception as decode_error:
                    body = "Could not decode message body"

                email_data = {
                    'subject': subject,
                    'sender': sender,
                    'date': date,
                    'body': body,
                    'id': msg['id'],
                    'is_unread': True
                }

                # Apply additional spam filtering
                if is_likely_spam(email_data):
                    print(f"🚫 Filtered out likely spam: {subject} from {sender}")
                    continue  # Skip this email

                # Store email in database
                store_email_in_db(email_data)

                emails.append(email_data)
                
            except Exception as e:
                print(f"Error processing message {msg['id']}: {e}")
                continue

        print(f"Retrieved {len(emails)} unread emails (stored in DB)")
        return emails
        
    except Exception as e:
        print(f"Error connecting to Gmail API: {e}")
        return []

@csrf_exempt
def mark_email_read(request):
    """AJAX endpoint to mark a specific email as read and remove from database"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            message_id = data.get('message_id')
            
            if not message_id:
                return JsonResponse({'success': False, 'error': 'No message ID provided'})
            
            # Get Gmail service
            creds = None
            token_path = os.path.join(settings.BASE_DIR, 'token.pickle')
            
            if os.path.exists(token_path):
                with open(token_path, 'rb') as token:
                    creds = pickle.load(token)
            
            if not creds or not creds.valid:
                return JsonResponse({'success': False, 'error': 'Gmail authentication required'})
            
            service = build('gmail', 'v1', credentials=creds)
            
            # Mark the email as read in Gmail
            if mark_as_read(service, message_id):
                # Remove email from database
                try:
                    email_obj = Email.objects.get(gmail_id=message_id)
                    email_subject = email_obj.subject
                    email_obj.delete()
                    print(f"Removed email from DB: {email_subject}")
                except Email.DoesNotExist:
                    print(f"Email with ID {message_id} not found in DB")
                
                return JsonResponse({'success': True})
            else:
                return JsonResponse({'success': False, 'error': 'Failed to mark as read'})
                
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Invalid request method'})

def emails_view(request):
    """View to display unread emails (last 20)"""
    # First, fetch and store any new emails (already limited to 25 by Gmail API)
    get_emails()
    
    # Then get emails from database to ensure we have gmail_id properly
    from .models import Email
    emails = Email.objects.filter(is_unread=True).order_by('-created_at')[:25]
    
    return render(request, 'core/emails.html', {'emails': emails})

@csrf_exempt
def api_get_emails(request):
    """API endpoint to get unread emails in JSON format for Agent1"""
    if request.method == 'GET':
        try:
            # Force refresh parameter
            force_refresh = request.GET.get('refresh', 'false').lower() == 'true'
            
            if force_refresh:
                # Clear any cached data by deleting all emails from DB
                from .models import Email
                Email.objects.all().delete()
                print("🔄 Forced refresh: Cleared email cache")
            
            emails = get_emails()
            
            # Convert emails to JSON-serializable format
            email_data = []
            for email in emails:
                email_data.append({
                    'id': email.get('id', ''),
                    'subject': email.get('subject', ''),
                    'sender': email.get('sender', ''),
                    'date': email.get('date', ''),
                    'body': email.get('body', ''),
                    'snippet': email.get('snippet', '')
                })
            
            return JsonResponse({
                'success': True,
                'emails': email_data,
                'count': len(email_data),
                'refreshed': force_refresh
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    return JsonResponse({'success': False, 'error': 'Only GET method allowed'})

@csrf_exempt
def api_mark_email_read(request):
    """API endpoint to mark an email as read for Agent1"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            message_id = data.get('message_id')
            
            if not message_id:
                return JsonResponse({'success': False, 'error': 'No message ID provided'})
            
            # Get Gmail service
            creds = None
            token_path = os.path.join(settings.BASE_DIR, 'token.pickle')
            
            if os.path.exists(token_path):
                with open(token_path, 'rb') as token:
                    creds = pickle.load(token)
            
            if not creds or not creds.valid:
                return JsonResponse({'success': False, 'error': 'Gmail authentication required'})
            
            service = build('gmail', 'v1', credentials=creds)
            
            # Mark the email as read in Gmail
            if mark_as_read(service, message_id):
                # Remove email from database
                try:
                    email_obj = Email.objects.get(gmail_id=message_id)
                    email_subject = email_obj.subject
                    email_obj.delete()
                    return JsonResponse({'success': True, 'message': f'Email "{email_subject}" marked as read'})
                except Email.DoesNotExist:
                    return JsonResponse({'success': True, 'message': 'Email marked as read in Gmail'})
            else:
                return JsonResponse({'success': False, 'error': 'Failed to mark as read'})
                
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Only POST method allowed'})

@csrf_exempt 
def api_email_count(request):
    """API endpoint to get count of unread emails for Agent1"""
    if request.method == 'GET':
        try:
            emails = get_emails()
            return JsonResponse({
                'success': True,
                'unread_count': len(emails)
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    return JsonResponse({'success': False, 'error': 'Only GET method allowed'})

@csrf_exempt
def api_refresh_emails(request):
    """API endpoint to force refresh Gmail data"""
    if request.method == 'POST':
        try:
            from .models import Email
            
            # Clear all cached emails
            deleted_count = Email.objects.all().count()
            Email.objects.all().delete()
            
            # Fetch fresh emails from Gmail
            fresh_emails = get_emails()
            
            return JsonResponse({
                'success': True,
                'message': f'Refreshed Gmail data. Cleared {deleted_count} cached emails, fetched {len(fresh_emails)} new emails.',
                'new_count': len(fresh_emails)
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    return JsonResponse({'success': False, 'error': 'Only POST method allowed'})

def dashboard_view(request):
    """View for the agent dashboard"""
    try:
        from .agents.manager import agent_manager
        agent_status = agent_manager.get_agent_status()
        system_health = agent_manager.get_system_health()
    except Exception as e:
        agent_status = {'error': str(e)}
        system_health = {'overall_status': 'critical', 'error': str(e)}
    
    context = {
        'agent_status': agent_status,
        'system_health': system_health
    }
    return render(request, 'core/dashboard.html', context)

@csrf_exempt
def upload_linkedin_profile(request):
    """Handle LinkedIn PDF profile upload"""
    if request.method == 'POST':
        try:
            from .agents.manager import agent_manager
            
            if 'linkedin_pdf' not in request.FILES:
                return JsonResponse({
                    'success': False,
                    'error': 'No PDF file uploaded'
                })
            
            uploaded_file = request.FILES['linkedin_pdf']
            
            # Validate file
            if not uploaded_file.name.lower().endswith('.pdf'):
                return JsonResponse({
                    'success': False,
                    'error': 'Please upload a PDF file'
                })
            
            if uploaded_file.size > 10 * 1024 * 1024:  # 10MB limit
                return JsonResponse({
                    'success': False,
                    'error': 'File size must be less than 10MB'
                })
            
            # Create upload directory if it doesn't exist
            upload_dir = os.path.join(settings.MEDIA_ROOT, 'linkedin_profiles')
            os.makedirs(upload_dir, exist_ok=True)
            
            # Save file temporarily
            file_name = f"linkedin_profile_{request.session.session_key or 'temp'}_{uploaded_file.name}"
            file_path = os.path.join(upload_dir, file_name)
            
            # Write file content
            with open(file_path, 'wb') as f:
                for chunk in uploaded_file.chunks():
                    f.write(chunk)
            
            # Process with LinkedIn analyzer
            result = agent_manager.upload_linkedin_profile(file_path)
            
            # Include the analysis in the response for immediate display
            if result.get('success') and result.get('profile_analysis'):
                result['analysis'] = result['profile_analysis']
            
            # Clean up temporary file
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
            except Exception as e:
                print(f"Warning: Could not delete temporary file: {e}")
            
            return JsonResponse(result)
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Error processing LinkedIn profile: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'error': 'Only POST method allowed'})

@csrf_exempt
def analyze_emails_personalized(request):
    """Analyze emails with LinkedIn personalization"""
    if request.method == 'POST':
        try:
            from .agents.manager import agent_manager
            
            # Get emails from database or fetch fresh ones
            emails = []
            try:
                # Fetch fresh emails
                gmail_service = get_gmail_service()
                if gmail_service:
                    results = gmail_service.users().messages().list(
                        userId='me', 
                        maxResults=25,
                        q='is:unread'  # Only unread emails
                    ).execute()
                    
                    messages = results.get('messages', [])
                    
                    for message in messages:
                        msg = gmail_service.users().messages().get(
                            userId='me', 
                            id=message['id'],
                            format='full'
                        ).execute()
                        
                        email_data = parse_email_message(msg)
                        if email_data and not is_likely_spam(email_data):
                            emails.append(email_data)
                else:
                    raise Exception("Gmail service not available")
                        
            except Exception as e:
                print(f"Error fetching emails: {e}")
                # Fallback to database emails if Gmail fetch fails
                db_emails = Email.objects.all()[:25]
                emails = [email.to_dict() for email in db_emails]
            
            # Analyze with personalization - pass user if available
            user_id = None
            if hasattr(request, 'user') and request.user.is_authenticated:
                user_id = request.user.id
            
            result = agent_manager.analyze_emails_with_personalization(emails, user_id)
            
            # Add LinkedIn profile data if available
            linkedin_analyzer = agent_manager.agents.get('linkedin_analyzer')
            if linkedin_analyzer:
                linkedin_profile = linkedin_analyzer.get_profile_analysis()
                if linkedin_profile and linkedin_profile.get('status') == 'success':
                    result['linkedin_profile'] = linkedin_profile
            
            return JsonResponse(result)
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Error in personalized email analysis: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'error': 'Only POST method allowed'})

@csrf_exempt
def logout_gmail(request):
    """Logout from Gmail by deleting the token.pickle file, clearing all cache, and updating user profile"""
    if request.method == 'POST':
        try:
            # Path to the token.pickle file
            token_path = os.path.join(os.path.dirname(__file__), '..', 'token.pickle')
            
            # Delete token file if it exists
            if os.path.exists(token_path):
                os.remove(token_path)
                print("Token file deleted successfully")
            
            # Update user profile if user is authenticated
            if hasattr(request, 'user') and request.user.is_authenticated:
                try:
                    from .models import UserProfile
                    profile = UserProfile.objects.get(user=request.user)
                    profile.gmail_authenticated = False
                    profile.save()
                    print(f"Updated gmail_authenticated to False for user: {request.user.username}")
                except UserProfile.DoesNotExist:
                    pass  # Profile doesn't exist, that's okay
            
            # Clear all cached emails from database
            try:
                Email.objects.all().delete()
                print("All cached emails deleted from database")
            except Exception as e:
                print(f"Error deleting emails: {e}")
            
            # Clear Django session data before logout
            request.session.flush()
            print("Session data cleared")
            
            # Also logout the Django user session
            from django.contrib.auth import logout
            logout(request)
            
            # Create response with cache-busting headers
            response = JsonResponse({
                'success': True,
                'message': 'Successfully logged out from Gmail and cleared all cache'
            })
            
            # Add cache-control headers to prevent browser caching
            response['Cache-Control'] = 'no-cache, no-store, must-revalidate, private'
            response['Pragma'] = 'no-cache'
            response['Expires'] = '0'
            response['Last-Modified'] = 'Thu, 01 Jan 1970 00:00:00 GMT'
            
            return response
                
        except Exception as e:
            print(f"Error during logout: {e}")
            return JsonResponse({
                'success': False,
                'error': f'Error logging out: {str(e)}'
            })
    
    return JsonResponse({'success': False, 'error': 'Only POST method allowed'})

def priority_emails_view(request):
    """View for displaying emails sorted by priority - loads immediately and shows progress"""
    try:
        from .agents.manager import agent_manager
        
        # Check if we have recent analysis
        has_cached_results = agent_manager.has_recent_analysis()
        
        if has_cached_results:
            # Load cached results immediately
            orchestrator_result = agent_manager.get_cached_analysis_results()
            
            priority_emails = {}
            total_emails = 0
            
            if orchestrator_result.get('status') == 'success':
                priority_emails = orchestrator_result.get('priority_emails', {})
                total_emails = orchestrator_result.get('processed_count', 0)
            
            # Calculate priority statistics
            priority_stats = {}
            for priority, emails in priority_emails.items():
                priority_stats[priority] = len(emails)
            
            context = {
                'priority_emails': priority_emails,
                'priority_stats': priority_stats,
                'total_emails': total_emails,
                'page_title': 'Priority Sorted Emails',
                'orchestrator_status': orchestrator_result.get('status', 'unknown'),
                'is_from_cache': True,
                'processing_timestamp': orchestrator_result.get('processing_timestamp', ''),
                'cache_info': 'Using cached data',
                'needs_analysis': False
            }
        else:
            # No cached results - load page immediately and trigger analysis via JavaScript
            context = {
                'priority_emails': {},
                'priority_stats': {},
                'total_emails': 0,
                'page_title': 'Priority Sorted Emails',
                'orchestrator_status': 'needs_analysis',
                'is_from_cache': False,
                'processing_timestamp': '',
                'cache_info': 'Analysis needed',
                'needs_analysis': True
            }
        
        return render(request, 'core/priority_emails.html', context)
        
    except Exception as e:
        print(f"Error in priority_emails_view: {e}")
        context = {
            'priority_emails': {},
            'priority_stats': {},
            'total_emails': 0,
            'error': str(e),
            'page_title': 'Priority Sorted Emails',
            'is_from_cache': False,
            'needs_analysis': False
        }
        return render(request, 'core/priority_emails.html', context)

def category_emails_view(request):
    """View for displaying emails sorted by categories - loads immediately and shows progress"""
    try:
        from .agents.manager import agent_manager
        
        # Check if we have recent analysis
        has_cached_results = agent_manager.has_recent_analysis()
        
        if has_cached_results:
            # Load cached results immediately
            orchestrator_result = agent_manager.get_cached_analysis_results()
            
            categorized_emails = {}
            total_emails = 0
            
            if orchestrator_result.get('status') == 'success':
                categorized_emails = orchestrator_result.get('categorized_emails', {})
                total_emails = orchestrator_result.get('processed_count', 0)
            
            # Calculate category statistics
            category_stats = {}
            for category, emails in categorized_emails.items():
                category_stats[category] = len(emails)
            
            # Find largest category
            largest_category_count = max(category_stats.values()) if category_stats else 0
            
            # Sort categories by email count (descending)
            sorted_categories = sorted(categorized_emails.items(), 
                                     key=lambda x: len(x[1]), reverse=True)
            
            context = {
                'categorized_emails': dict(sorted_categories),
                'category_stats': category_stats,
                'total_emails': total_emails,
                'total_categories': len(categorized_emails),
                'largest_category_count': largest_category_count,
                'page_title': 'Category Sorted Emails',
                'orchestrator_status': orchestrator_result.get('status', 'unknown'),
                'is_from_cache': True,
                'processing_timestamp': orchestrator_result.get('processing_timestamp', ''),
                'cache_info': 'Using cached data',
                'needs_analysis': False
            }
        else:
            # No cached results - load page immediately and trigger analysis via JavaScript
            context = {
                'categorized_emails': {},
                'category_stats': {},
                'total_emails': 0,
                'total_categories': 0,
                'largest_category_count': 0,
                'page_title': 'Category Sorted Emails',
                'orchestrator_status': 'needs_analysis',
                'is_from_cache': False,
                'processing_timestamp': '',
                'cache_info': 'Analysis needed',
                'needs_analysis': True
            }
        
        return render(request, 'core/category_emails.html', context)
        
    except Exception as e:
        print(f"Error in category_emails_view: {e}")
        context = {
            'categorized_emails': {},
            'category_stats': {},
            'total_emails': 0,
            'total_categories': 0,
            'largest_category_count': 0,
            'error': str(e),
            'page_title': 'Category Sorted Emails',
            'is_from_cache': False,
            'needs_analysis': False
        }
        return render(request, 'core/category_emails.html', context)