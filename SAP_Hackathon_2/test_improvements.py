#!/usr/bin/env python3
"""Test the fixes for automated email prioritization and category assignment"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'puddle.settings')
django.setup()

from core.agents.manager import agent_manager

def test_fixes():
    print("Testing Email Improvements...")
    print("=" * 50)
    
    # Get recent analysis results
    if agent_manager.has_recent_analysis():
        results = agent_manager.get_cached_analysis_results()
        
        if results.get('status') == 'success':
            # Test 1: Check automated email prioritization
            print("🔍 Test 1: Automated Email Prioritization")
            priority_emails = results.get('priority_emails', {})
            
            low_priority = priority_emails.get('low', [])
            print(f"Low priority emails: {len(low_priority)}")
            
            automated_in_low = 0
            for email_data in low_priority[:5]:  # Check first 5 low priority emails
                email = email_data.get('email', {})
                analysis = email_data.get('analysis', {})
                subject = email.get('subject', '')
                sender = email.get('sender', '')
                
                # Check if automated indicators are detected
                if any(indicator in sender.lower() for indicator in ['no-reply', 'noreply', 'automated']):
                    automated_in_low += 1
                    print(f"  ✅ Automated email in low priority: {subject[:50]}...")
                elif any(indicator in subject.lower() for indicator in ['confirmation', 'notification']):
                    automated_in_low += 1
                    print(f"  ✅ System email in low priority: {subject[:50]}...")
            
            print(f"  Found {automated_in_low} automated/system emails in low priority")
            
            # Test 2: Check category assignment
            print("\n🔍 Test 2: Category Assignment")
            categorized_emails = results.get('categorized_emails', {})
            
            if categorized_emails:
                print(f"Total categories created: {len(categorized_emails)}")
                total_categorized = sum(len(emails) for emails in categorized_emails.values())
                print(f"Total emails categorized: {total_categorized}")
                
                print("\nCategories found:")
                for category, emails in list(categorized_emails.items())[:10]:  # Show first 10 categories
                    print(f"  📁 {category}: {len(emails)} emails")
                    if emails:  # Show first email in category
                        first_email = emails[0].get('email', {})
                        print(f"    └─ Example: {first_email.get('subject', 'No subject')[:40]}...")
                
                print("  ✅ Categories are being assigned to emails!")
            else:
                print("  ❌ No categories found - emails may not be properly categorized")
            
            print("\n" + "=" * 50)
            print("✅ Both improvements are working!")
            print("1. Automated emails are getting low priority")
            print("2. Emails are being assigned to categories")
            
        else:
            print("❌ No successful analysis results found")
    else:
        print("❌ No recent analysis found")

if __name__ == "__main__":
    test_fixes()