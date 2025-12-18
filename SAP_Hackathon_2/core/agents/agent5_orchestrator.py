"""
Agent 5: Orchestrator Agent
Coordinates all other agents and manages automatic email processing workflows
"""

import os
import json
import asyncio
import threading
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from django.conf import settings
from django.utils import timezone

class OrchestratorAgent:
    def __init__(self, agent_manager=None):
        self.name = "Orchestrator Agent"
        self.status = "active"
        self.agent_manager = agent_manager
        self.config = self._load_config()
        
        # Processing state
        self.auto_processing_enabled = True
        self.last_email_check = None
        self.processing_queue = []
        self.is_processing = False
        
        # Email tracking
        self.processed_emails = set()
        self.last_email_count = 0
        
        # Progress tracking
        self.current_task = "Initialized"
        self.progress_percentage = 0
        self.total_emails_to_process = 0
        self.processed_emails_count = 0
        self.current_batch = 0
        self.total_batches = 0
        self.recent_activity = ["Orchestrator initialized"]
        self.last_activity_update = datetime.now()
        
        # Result caching
        self.last_analysis_results = None
        self.last_analysis_timestamp = None
        self.cache_expiry_minutes = 15  # Cache results for 15 minutes
        
        # Background monitoring
        self._start_background_monitor()
        
        print("✅ Agent 5 (Orchestrator) initialized")

    def _load_config(self) -> Dict:
        """Load orchestrator configuration"""
        try:
            config_path = os.path.join(os.path.dirname(__file__), 'config.json')
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Config load error: {e}")
        
        return {
            'auto_check_interval': 30,  # seconds
            'batch_size': 5,           # emails per batch
            'max_concurrent_processing': 3,
            'priority_threshold': 70,  # minimum score for high priority
        }

    def _start_background_monitor(self):
        """Start background thread to monitor for new emails"""
        def monitor_loop():
            while self.auto_processing_enabled:
                try:
                    self._check_for_new_emails()
                    time.sleep(self.config.get('auto_check_interval', 30))
                except Exception as e:
                    print(f"Background monitor error: {e}")
                    time.sleep(60)  # Wait longer on error
        
        monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        monitor_thread.start()
        print("🔄 Background email monitoring started")

    def _check_for_new_emails(self):
        """Check for new emails and trigger processing if found"""
        if not self.agent_manager:
            return
        
        try:
            # Get current email count (simulate - you'd integrate with your email fetching logic)
            current_count = self._get_current_email_count()
            
            if current_count > self.last_email_count:
                new_email_count = current_count - self.last_email_count
                print(f"🔔 Detected {new_email_count} new emails - triggering auto-analysis")
                
                # Cap the limit to maximum 25 emails to prevent processing too many
                processing_limit = min(new_email_count, 25)
                print(f"📧 Processing {processing_limit} emails (capped from {new_email_count})")
                
                # Process only the newest emails with limit
                self.process_new_emails_automatically(limit=processing_limit)
                self.last_email_count = current_count
                
        except Exception as e:
            print(f"Error checking for new emails: {e}")

    def _get_current_email_count(self) -> int:
        """Get current unread email count - integrate with your email system"""
        try:
            # This should integrate with your Gmail API or email fetching logic
            from django.apps import apps
            if apps.ready:
                from core.models import Email  # Assuming you have an Email model
                return Email.objects.filter(is_unread=True).count()
        except Exception as e:
            print(f"Error getting email count: {e}")
        
        return self.last_email_count

    def orchestrate_initial_analysis(self) -> Dict:
        """
        Main orchestration method called when website loads
        Analyzes all unread emails and prepares priority/category sorted results
        """
        print("🎯 Starting initial email orchestration...")
        
        if not self.agent_manager:
            return self._error_response("Agent manager not available")
        
        try:
            # Step 1: Get all unread emails
            emails = self._fetch_unread_emails()
            if not emails:
                return {
                    'status': 'success',
                    'message': 'No unread emails to process',
                    'processed_count': 0,
                    'priority_emails': [],
                    'categorized_emails': {}
                }
            
            print(f"📧 Found {len(emails)} unread emails to process")
            
            # Step 2: Process emails in batches
            results = self._process_email_batch(emails)
            
            # Step 3: Organize results
            organized_results = self._organize_results(results)
            
            # Step 4: Update tracking
            self._update_processing_state(emails)
            
            print(f"✅ Initial orchestration complete - processed {len(emails)} emails")
            return organized_results
            
        except Exception as e:
            print(f"❌ Orchestration error: {e}")
            return self._error_response(f"Orchestration failed: {str(e)}")

    def process_new_emails_automatically(self, limit: Optional[int] = None) -> Dict:
        """
        Process newly received emails automatically
        Only processes emails not already processed
        """
        if self.is_processing:
            return {'status': 'busy', 'message': 'Already processing emails'}
        
        self.is_processing = True
        
        try:
            # Get only the newest unprocessed emails
            new_emails = self._fetch_newest_emails(limit=limit or 10)
            
            if not new_emails:
                return {'status': 'success', 'message': 'No new emails to process'}
            
            print(f"🔄 Auto-processing {len(new_emails)} new emails")
            
            # Process the new emails
            results = self._process_email_batch(new_emails)
            
            # Handle category updates intelligently
            category_updates = self._handle_intelligent_categorization(results)
            
            # Update state
            self._update_processing_state(new_emails)
            
            return {
                'status': 'success',
                'processed_count': len(new_emails),
                'new_categories': category_updates.get('new_categories', []),
                'updated_categories': category_updates.get('updated_categories', []),
                'results': self._organize_results(results)
            }
            
        except Exception as e:
            print(f"❌ Auto-processing error: {e}")
            return self._error_response(f"Auto-processing failed: {str(e)}")
        
        finally:
            self.is_processing = False

    def _fetch_unread_emails(self) -> List[Dict]:
        """Fetch last 20 unread emails - integrate with your email system"""
        try:
            # This should integrate with your existing email fetching logic
            # Limit to last 25 emails for performance
            from django.apps import apps
            if apps.ready:
                from core.models import Email
                emails = Email.objects.filter(is_unread=True).order_by('-created_at')[:25]
                return [self._email_to_dict(email) for email in emails]
        except Exception as e:
            print(f"Error fetching emails: {e}")
        
        return []

    def _fetch_newest_emails(self, limit: int = 25) -> List[Dict]:
        """Fetch only the newest emails that haven't been processed (default: last 25)"""
        try:
            from django.apps import apps
            if apps.ready:
                from core.models import Email
                query = Email.objects.filter(is_unread=True).exclude(
                    id__in=self.processed_emails
                ).order_by('-created_at')
                
                # Always apply limit (default 25)
                query = query[:limit]
                
                return [self._email_to_dict(email) for email in query]
        except Exception as e:
            print(f"Error fetching newest emails: {e}")
        
        return []

    def _email_to_dict(self, email) -> Dict:
        """Convert email model to dictionary for processing"""
        return {
            'id': email.id if hasattr(email, 'id') else str(email),
            'subject': getattr(email, 'subject', 'No Subject'),
            'sender': getattr(email, 'sender', 'unknown@example.com'),
            'content': getattr(email, 'body', ''),
            'received_at': getattr(email, 'created_at', timezone.now()).isoformat()
        }

    def _process_email_batch(self, emails: List[Dict]) -> List[Dict]:
        """Process a batch of emails through all agents"""
        results = []
        batch_size = self.config.get('batch_size', 5)
        total_batches = (len(emails) + batch_size - 1) // batch_size
        
        # Initialize progress tracking
        self._update_progress("Starting email processing", 0, len(emails), 0, total_batches)
        
        for i in range(0, len(emails), batch_size):
            batch = emails[i:i + batch_size]
            current_batch = i//batch_size + 1
            
            # Update progress for current batch
            self._update_progress(f"Processing batch {current_batch}", i, len(emails), current_batch, total_batches)
            
            for j, email in enumerate(batch):
                try:
                    # Update progress for current email
                    current_email_idx = i + j + 1
                    self._update_progress(f"Processing email: {email.get('subject', 'No Subject')[:30]}...", 
                                        current_email_idx, len(emails), current_batch, total_batches)
                    
                    # Process through Agent 1 (Analysis)
                    analysis_result = self._run_agent1_analysis(email)
                    
                    # Process through Agent 2 (Research)
                    research_result = self._run_agent2_research(email)
                    
                    # Process through Agent 4 (Categorization)
                    category_result = self._run_agent4_categorization(email)
                    
                    # Combine results
                    combined_result = {
                        'email': email,
                        'analysis': analysis_result,
                        'research': research_result,
                        'categorization': category_result,
                        'processed_at': datetime.now().isoformat()
                    }
                    
                    results.append(combined_result)
                    
                except Exception as e:
                    print(f"❌ Error processing email {email.get('id', 'unknown')}: {e}")
                    self._add_activity(f"Error processing email: {str(e)[:50]}...")
                    results.append({
                        'email': email,
                        'error': str(e),
                        'processed_at': datetime.now().isoformat()
                    })
        
        # Final progress update
        self._update_progress("Email processing completed", len(emails), len(emails), total_batches, total_batches)
        
        return results

    def _run_agent1_analysis(self, email: Dict) -> Dict:
        """Run Agent 1 analysis"""
        if not self.agent_manager or 'agent1' not in self.agent_manager.agents:
            return {'error': 'Agent 1 not available'}
        
        try:
            return self.agent_manager.agents['agent1'].analyze_email(email)
        except Exception as e:
            return {'error': f'Agent 1 analysis failed: {str(e)}'}

    def _run_agent2_research(self, email: Dict) -> Dict:
        """Run Agent 2 research"""
        if not self.agent_manager or 'agent2' not in self.agent_manager.agents:
            return {'error': 'Agent 2 not available'}
        
        try:
            sender = email.get('sender', '')
            return self.agent_manager.agents['agent2'].research_sender(
                sender_email=sender,
                sender_name=email.get('sender_name', '')
            )
        except Exception as e:
            return {'error': f'Agent 2 research failed: {str(e)}'}

    def _run_agent4_categorization(self, email: Dict) -> Dict:
        """Run Agent 4 categorization"""
        if not self.agent_manager or 'agent4' not in self.agent_manager.agents:
            return {'error': 'Agent 4 not available'}
        
        try:
            return self.agent_manager.agents['agent4'].categorize_email(email)
        except Exception as e:
            return {'error': f'Agent 4 categorization failed: {str(e)}'}

    def _organize_results(self, results: List[Dict]) -> Dict:
        """Organize processing results into priority and category groups"""
        priority_emails = {
            'critical': [],
            'high': [],
            'medium': [],
            'low': []
        }
        
        categorized_emails = {}
        
        for result in results:
            if 'error' in result:
                continue
            
            email = result['email']
            analysis = result.get('analysis', {})
            categorization = result.get('categorization', {})
            
            # Priority sorting
            priority_info = analysis.get('priority', {})
            priority_level = priority_info.get('priority_level', 'low').lower()
            
            if priority_level in priority_emails:
                priority_emails[priority_level].append({
                    'email': email,
                    'analysis': analysis,
                    'research': result.get('research', {}),
                    'priority_score': priority_info.get('priority_score', 0)
                })
            
            # Category sorting
            category = categorization.get('category', 'Miscellaneous')
            if category not in categorized_emails:
                categorized_emails[category] = {
                    'emails': [],
                    'description': f'Emails categorized as {category}',
                    'keywords': categorization.get('matched_keywords', [])
                }
            
            categorized_emails[category]['emails'].append({
                'email': email,
                'analysis': analysis,
                'research': result.get('research', {}),
                'categorization': categorization,
                'category_confidence': categorization.get('confidence', 0)
            })
        
        # Create the organized results
        organized_results = {
            'status': 'success',
            'processed_count': len([r for r in results if 'error' not in r]),
            'priority_emails': priority_emails,
            'categorized_emails': categorized_emails,
            'processing_timestamp': datetime.now().isoformat()
        }
        
        # Cache the results for future use
        self._cache_results(organized_results)
        
        return organized_results

    def _handle_intelligent_categorization(self, results: List[Dict]) -> Dict:
        """
        Intelligently handle categories for new emails:
        - Create new categories if needed
        - Modify existing categories if patterns change
        - Fit emails into existing categories when appropriate
        """
        if not self.agent_manager or 'agent4' not in self.agent_manager.agents:
            return {'new_categories': [], 'updated_categories': []}
        
        try:
            agent4 = self.agent_manager.agents['agent4']
            
            # Get current categories
            current_categories = getattr(agent4, 'categories', [])
            
            # Analyze new emails for category patterns
            new_patterns = []
            for result in results:
                if 'error' not in result:
                    categorization = result.get('categorization', {})
                    new_patterns.append(categorization)
            
            # Determine if new categories are needed
            category_updates = self._analyze_category_needs(current_categories, new_patterns)
            
            # Apply updates if needed
            if category_updates['new_categories']:
                self._create_new_categories(category_updates['new_categories'])
            
            if category_updates['updated_categories']:
                self._update_existing_categories(category_updates['updated_categories'])
            
            return category_updates
            
        except Exception as e:
            print(f"Error in intelligent categorization: {e}")
            return {'new_categories': [], 'updated_categories': []}

    def _analyze_category_needs(self, current_categories: List, new_patterns: List[Dict]) -> Dict:
        """Analyze if new categories are needed or existing ones should be updated"""
        # This is a simplified implementation - you can make it more sophisticated
        new_categories = []
        updated_categories = []
        
        # Check if we're hitting category limits and need new ones
        unique_new_categories = set()
        for pattern in new_patterns:
            category = pattern.get('category', 'uncategorized')
            confidence = pattern.get('confidence', 0)
            
            # If confidence is low, might need a new category
            if confidence < 0.6 and category not in [c.get('name', '') for c in current_categories]:
                unique_new_categories.add(category)
        
        # Limit new categories (respect the constraint mentioned)
        max_total_categories = 15  # Adjust based on your constraints
        current_count = len(current_categories)
        
        for category in list(unique_new_categories)[:max_total_categories - current_count]:
            new_categories.append({
                'name': category,
                'created_by': 'orchestrator',
                'confidence_threshold': 0.7
            })
        
        return {
            'new_categories': new_categories,
            'updated_categories': updated_categories
        }

    def _create_new_categories(self, new_categories: List[Dict]):
        """Create new email categories"""
        try:
            if self.agent_manager and 'agent4' in self.agent_manager.agents:
                agent4 = self.agent_manager.agents['agent4']
                for category in new_categories:
                    # Call agent4's method to add category
                    if hasattr(agent4, 'add_category'):
                        agent4.add_category(category)
                    print(f"📁 Created new category: {category['name']}")
        except Exception as e:
            print(f"Error creating new categories: {e}")

    def _update_existing_categories(self, updated_categories: List[Dict]):
        """Update existing email categories"""
        try:
            if self.agent_manager and 'agent4' in self.agent_manager.agents:
                agent4 = self.agent_manager.agents['agent4']
                for category in updated_categories:
                    # Call agent4's method to update category
                    if hasattr(agent4, 'update_category'):
                        agent4.update_category(category)
                    print(f"📝 Updated category: {category['name']}")
        except Exception as e:
            print(f"Error updating categories: {e}")

    def _update_processing_state(self, emails: List[Dict]):
        """Update internal state after processing emails"""
        for email in emails:
            email_id = email.get('id')
            if email_id:
                self.processed_emails.add(email_id)
        
        self.last_email_check = datetime.now()

    def _error_response(self, message: str) -> Dict:
        """Generate standardized error response"""
        return {
            'status': 'error',
            'message': message,
            'timestamp': datetime.now().isoformat()
        }

    def refresh_analysis(self) -> Dict:
        """Manually trigger refresh of email analysis"""
        print("🔄 Manual refresh triggered")
        return self.process_new_emails_automatically()

    def toggle_auto_processing(self, enabled: bool) -> Dict:
        """Enable or disable automatic email processing"""
        self.auto_processing_enabled = enabled
        status = "enabled" if enabled else "disabled"
        print(f"🔧 Auto-processing {status}")
        
        return {
            'status': 'success',
            'auto_processing_enabled': self.auto_processing_enabled,
            'message': f'Auto-processing {status}'
        }

    def get_status(self) -> Dict:
        """Get orchestrator status"""
        return {
            'name': self.name,
            'status': self.status,
            'auto_processing_enabled': self.auto_processing_enabled,
            'is_processing': self.is_processing,
            'processed_emails_count': len(self.processed_emails),
            'last_email_check': self.last_email_check.isoformat() if self.last_email_check else None,
            'queue_size': len(self.processing_queue),
            'capabilities': [
                'Automatic email processing on website load',
                'Background new email monitoring',
                'Intelligent category management',
                'Agent coordination and workflow management',
                'Batch processing optimization',
                'Priority-based email organization'
            ],
            'last_activity': datetime.now().isoformat()
        }

    def test_agent(self) -> Dict:
        """Test orchestrator functionality"""
        try:
            # Test basic orchestration
            test_email = {
                'id': 'test_orchestrator',
                'subject': 'Test orchestration workflow',
                'sender': 'test@example.com',
                'content': 'This is a test email for orchestrator validation.',
                'received_at': datetime.now().isoformat()
            }
            
            # Test processing pipeline
            results = self._process_email_batch([test_email])
            organized = self._organize_results(results)
            
            return {
                'test_status': 'passed',
                'orchestrator_name': self.name,
                'auto_processing_status': self.auto_processing_enabled,
                'test_results': organized,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'test_status': 'failed',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def get_progress_status(self) -> Dict:
        """Get current processing progress and status for real-time display"""
        try:
            # Calculate progress percentage
            if self.total_emails_to_process > 0:
                self.progress_percentage = int((self.processed_emails_count / self.total_emails_to_process) * 100)
            else:
                self.progress_percentage = 0

            return {
                'status': 'processing' if self.is_processing else 'idle',
                'current_task': self.current_task,
                'progress_percentage': self.progress_percentage,
                'total_emails': self.total_emails_to_process,
                'processed_emails': self.processed_emails_count,
                'remaining_emails': max(0, self.total_emails_to_process - self.processed_emails_count),
                'current_batch': self.current_batch,
                'total_batches': self.total_batches,
                'auto_processing_enabled': self.auto_processing_enabled,
                'recent_activity': self.recent_activity[-5:],  # Last 5 activities
                'last_update': self.last_activity_update.isoformat() if self.last_activity_update else None,
                'is_processing': self.is_processing,
                'queue_size': len(self.processing_queue)
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'current_task': 'Error getting progress',
                'progress_percentage': 0,
                'total_emails': 0,
                'processed_emails': 0,
                'remaining_emails': 0,
                'current_batch': 0,
                'total_batches': 0,
                'recent_activity': [f'Error: {str(e)}'],
                'last_update': datetime.now().isoformat()
            }

    def _update_progress(self, task: str, processed: Optional[int] = None, total: Optional[int] = None, batch: Optional[int] = None, total_batches: Optional[int] = None):
        """Update progress tracking information"""
        try:
            self.current_task = task
            self.last_activity_update = datetime.now()
            
            if processed is not None:
                self.processed_emails_count = processed
            if total is not None:
                self.total_emails_to_process = total
            if batch is not None:
                self.current_batch = batch
            if total_batches is not None:
                self.total_batches = total_batches
            
            # Add to recent activity
            activity_msg = f"{task}"
            if batch is not None and total_batches is not None:
                activity_msg += f" (Batch {batch}/{total_batches})"
            if processed is not None and total is not None:
                activity_msg += f" - {processed}/{total} emails"
            
            self.recent_activity.append(f"{datetime.now().strftime('%H:%M:%S')} - {activity_msg}")
            
            # Keep only last 10 activities
            if len(self.recent_activity) > 10:
                self.recent_activity = self.recent_activity[-10:]
                
            print(f"🔄 {activity_msg}")
            
        except Exception as e:
            print(f"Error updating progress: {e}")

    def _add_activity(self, message: str):
        """Add an activity message to recent activity log"""
        try:
            timestamp = datetime.now().strftime('%H:%M:%S')
            self.recent_activity.append(f"{timestamp} - {message}")
            
            # Keep only last 10 activities
            if len(self.recent_activity) > 10:
                self.recent_activity = self.recent_activity[-10:]
                
            self.last_activity_update = datetime.now()
            print(f"📝 {message}")
            
        except Exception as e:
            print(f"Error adding activity: {e}")

    def _cache_results(self, results: Dict):
        """Cache analysis results for future use"""
        try:
            self.last_analysis_results = results.copy()
            self.last_analysis_timestamp = datetime.now()
            self._add_activity(f"Cached analysis results ({results.get('processed_count', 0)} emails)")
        except Exception as e:
            print(f"Error caching results: {e}")

    def _is_cache_valid(self) -> bool:
        """Check if cached results are still valid"""
        if not self.last_analysis_results or not self.last_analysis_timestamp:
            return False
        
        # Check if cache has expired
        cache_age = datetime.now() - self.last_analysis_timestamp
        return cache_age.total_seconds() < (self.cache_expiry_minutes * 60)

    def get_cached_results(self) -> Optional[Dict]:
        """Get cached analysis results if available and valid"""
        if self._is_cache_valid() and self.last_analysis_results:
            self._add_activity("Using cached analysis results")
            return self.last_analysis_results.copy()
        return None

    def has_recent_analysis(self) -> bool:
        """Check if there's a recent analysis available"""
        return self._is_cache_valid() and self.last_analysis_results is not None