import os
import sys
import django

# Add the project directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'puddle.settings')
django.setup()

from core.agents.manager import agent_manager

def check_cached_results():
    """Check what's in the cached results"""
    print("🔍 Checking Cached Analysis Results")
    print("=" * 50)
    
    try:
        # Check if we have recent analysis
        has_recent = agent_manager.has_recent_analysis()
        print(f"Has recent analysis: {has_recent}")
        
        if has_recent:
            # Get cached results
            cached_results = agent_manager.get_cached_analysis_results()
            print(f"Cached results keys: {list(cached_results.keys())}")
            
            if 'categorized_emails' in cached_results:
                categorized_emails = cached_results['categorized_emails']
                print(f"Number of categories: {len(categorized_emails)}")
                
                for category, emails in categorized_emails.items():
                    print(f"  Category '{category}': {len(emails)} emails")
                    if len(emails) > 0:
                        print(f"    Sample email: {emails[0]['email'].get('subject', 'No subject')[:50]}...")
                    else:
                        print(f"    No emails in this category")
            
            # Check priority emails too
            if 'priority_emails' in cached_results:
                priority_emails = cached_results['priority_emails']
                print(f"\nPriority email counts:")
                for priority, emails in priority_emails.items():
                    print(f"  {priority}: {len(emails)} emails")
                    
        else:
            print("No cached results available")
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    check_cached_results()