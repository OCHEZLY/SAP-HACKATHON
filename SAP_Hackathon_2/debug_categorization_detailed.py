#!/usr/bin/env python
"""
Debug script to check categorization results in detail
"""
import os
import sys
import django
import json

# Add the project directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'puddle.settings')
django.setup()

from core.agents.manager import agent_manager

def debug_categorization():
    """Debug categorization in detail"""
    
    print("🔍 Debugging Categorization Results")
    print("=" * 60)
    
    try:
        # Check if we have recent analysis
        has_recent = agent_manager.has_recent_analysis()
        print(f"Has recent analysis: {has_recent}")
        
        if has_recent:
            # Get cached results
            cached_results = agent_manager.get_cached_analysis_results()
            print(f"Cached results keys: {list(cached_results.keys())}")
            print(f"Status: {cached_results.get('status')}")
            print(f"Processed count: {cached_results.get('processed_count')}")
            
            if 'categorized_emails' in cached_results:
                categorized_emails = cached_results['categorized_emails']
                print(f"\n📊 CATEGORIZED EMAILS:")
                print(f"Number of categories: {len(categorized_emails)}")
                
                for category, emails in categorized_emails.items():
                    print(f"\n📁 Category: '{category}'")
                    print(f"   Email count: {len(emails)}")
                    
                    if len(emails) > 0:
                        # Show first few emails in detail
                        for i, email_entry in enumerate(emails[:3]):  # Show first 3
                            email = email_entry.get('email', {})
                            print(f"   Email {i+1}: {email.get('subject', 'No subject')[:70]}...")
                            print(f"           From: {email.get('from', 'Unknown')}")
                            # Check if categorization info is included
                            if 'category_confidence' in email_entry:
                                print(f"           Confidence: {email_entry['category_confidence']}")
                    else:
                        print(f"   ❌ NO EMAILS ASSIGNED TO THIS CATEGORY")
                        
                # Check if there are uncategorized emails
                if 'uncategorized' in categorized_emails:
                    uncategorized = categorized_emails['uncategorized']
                    print(f"\n❓ Uncategorized emails: {len(uncategorized)}")
                        
            else:
                print("❌ No 'categorized_emails' key found in cached results")
                print(f"Available keys: {list(cached_results.keys())}")
            
            # Also check priority emails for comparison
            if 'priority_emails' in cached_results:
                priority_emails = cached_results['priority_emails']
                print(f"\n🚩 PRIORITY EMAILS (for comparison):")
                for priority, emails in priority_emails.items():
                    print(f"   {priority}: {len(emails)} emails")
                    
        else:
            print("❌ No cached results available")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_categorization()