"""
Agent Manager - Coordinates all 4 AI agents
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Optional
from django.conf import settings

try:
    # Import Django models for user profile data
    from django.contrib.auth.models import User
    from ..models import UserProfile, LinkedInProfile, UserPreferences
    
    from .agent1_analysis import EmailAnalysisAgent
    from .agent2_research import ResearchAgent  
    from .agent3_context import ContextDatabaseAgent
    from .agent4_categorization import EmailCategorizationAgent
    from .agent5_orchestrator import OrchestratorAgent
    from .linkedin_analyzer import LinkedInProfileAnalyzer
except ImportError as e:
    print(f"Agent import error: {e}")
    EmailAnalysisAgent = None
    ResearchAgent = None
    ContextDatabaseAgent = None
    EmailCategorizationAgent = None
    OrchestratorAgent = None
    LinkedInProfileAnalyzer = None

class AgentManager:
    def __init__(self):
        self.name = "Agent Manager"
        self.status = "initializing"
        
        # Initialize agents
        self.agents = {}
        self._initialize_agents()
        
        self.status = "active" if self.agents else "error"

    def _initialize_agents(self):
        """Initialize all agents"""
        try:
            if EmailAnalysisAgent:
                self.agents['agent1'] = EmailAnalysisAgent()
                print("✅ Agent 1 (Analysis) initialized")
            
            if ResearchAgent:
                self.agents['agent2'] = ResearchAgent()
                print("✅ Agent 2 (Research) initialized")
            
            if ContextDatabaseAgent:
                self.agents['agent3'] = ContextDatabaseAgent()
                print("✅ Agent 3 (Context DB) initialized")
            
            if EmailCategorizationAgent:
                self.agents['agent4'] = EmailCategorizationAgent()
                print("✅ Agent 4 (Categorization) initialized")
                
            if LinkedInProfileAnalyzer:
                self.agents['linkedin_analyzer'] = LinkedInProfileAnalyzer()
                print("✅ LinkedIn Profile Analyzer initialized")
            
            # Initialize orchestrator last so it can access other agents
            if OrchestratorAgent:
                self.agents['orchestrator'] = OrchestratorAgent(agent_manager=self)
                print("✅ Agent 5 (Orchestrator) initialized")
                
        except Exception as e:
            print(f"Agent initialization error: {e}")

    def get_user_profile_data(self, user_id: Optional[int] = None) -> Dict:
        """Get comprehensive user profile data for personalization"""
        try:
            if user_id is None:
                # If no specific user provided, get the first available user
                # In a real app, this would come from the request context
                user = User.objects.first()
            else:
                user = User.objects.get(id=user_id)
            
            if not user:
                return {}
            
            profile_data = {
                'user_id': getattr(user, 'id', None),
                'username': getattr(user, 'username', ''),
                'email': getattr(user, 'email', ''),
            }
            
            # Get user profile information
            try:
                user_profile = UserProfile.objects.get(user=user)
                profile_data['profile'] = {
                    'gmail_authenticated': user_profile.gmail_authenticated,
                    'onboarding_completed': user_profile.onboarding_completed,
                    'linkedin_profile_uploaded': user_profile.linkedin_profile_uploaded,
                    'preferences_set': user_profile.preferences_set,
                }
            except UserProfile.DoesNotExist:
                profile_data['profile'] = {}
            
            # Get LinkedIn profile data
            try:
                linkedin_profile = LinkedInProfile.objects.get(user=user)
                profile_data['linkedin'] = {
                    'uploaded': True,
                    'analysis_data': linkedin_profile.analysis_data or {},
                    'analyzed_at': linkedin_profile.analyzed_at.isoformat() if linkedin_profile.analyzed_at else None
                }
            except LinkedInProfile.DoesNotExist:
                profile_data['linkedin'] = {'uploaded': False}
            
            # Get user preferences
            try:
                preferences = UserPreferences.objects.get(user=user)
                profile_data['preferences'] = {
                    'priority_keywords': preferences.get_priority_keywords_list(),
                    'work_domains': preferences.get_work_domains_list(),
                    'important_contacts': preferences.get_important_contacts_list(),
                    'timezone': preferences.timezone,
                }
            except UserPreferences.DoesNotExist:
                profile_data['preferences'] = {}
            
            return profile_data
            
        except Exception as e:
            print(f"Error getting user profile data: {e}")
            return {}

    def get_agent_status(self) -> Dict:
        """Get status of all agents"""
        status = {
            'manager_status': self.status,
            'timestamp': datetime.now().isoformat(),
            'agents': {}
        }
        
        for agent_id, agent in self.agents.items():
            try:
                status['agents'][agent_id] = agent.get_status()
            except Exception as e:
                status['agents'][agent_id] = {
                    'name': f'Agent {agent_id}',
                    'status': 'error',
                    'error': str(e)
                }
        
        return status

    def test_agent(self, agent_id: str) -> Dict:
        """Test a specific agent"""
        if agent_id not in self.agents:
            return {
                'test_status': 'failed',
                'error': f'Agent {agent_id} not found',
                'timestamp': datetime.now().isoformat()
            }
        
        try:
            return self.agents[agent_id].test_agent()
        except Exception as e:
            return {
                'test_status': 'failed', 
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def test_all_agents(self) -> Dict:
        """Test all agents"""
        results = {
            'test_timestamp': datetime.now().isoformat(),
            'overall_status': 'testing',
            'agent_results': {}
        }
        
        passed = 0
        total = len(self.agents)
        
        for agent_id in self.agents:
            result = self.test_agent(agent_id)
            results['agent_results'][agent_id] = result
            
            if result.get('test_status') == 'passed':
                passed += 1
        
        results['overall_status'] = 'passed' if passed == total else 'partial' if passed > 0 else 'failed'
        results['summary'] = f"{passed}/{total} agents passed tests"
        
        return results

    def analyze_email(self, email_data: Dict) -> Dict:
        """Analyze email using Agent 1"""
        if 'agent1' not in self.agents:
            return {'error': 'Agent 1 (Analysis) not available'}
        
        try:
            return self.agents['agent1'].analyze_email(email_data)
        except Exception as e:
            return {'error': str(e)}

    def research_sender(self, sender_email: str, sender_name: Optional[str] = None) -> Dict:
        """Research sender using Agent 2"""
        if 'agent2' not in self.agents:
            return {'error': 'Agent 2 (Research) not available'}
        
        try:
            return self.agents['agent2'].research_sender(sender_email, sender_name)
        except Exception as e:
            return {'error': str(e)}

    def store_linkedin_profile(self, profile_data: Dict) -> Dict:
        """Store LinkedIn profile using Agent 3"""
        if 'agent3' not in self.agents:
            return {'error': 'Agent 3 (Context DB) not available'}
        
        try:
            return self.agents['agent3'].store_linkedin_profile(profile_data)
        except Exception as e:
            return {'error': str(e)}

    def categorize_email(self, email_data: Dict) -> Dict:
        """Categorize email using Agent 4"""
        if 'agent4' not in self.agents:
            return {'error': 'Agent 4 (Categorization) not available'}
        
        try:
            return self.agents['agent4'].categorize_email(email_data)
        except Exception as e:
            return {'error': str(e)}

    def process_email_full(self, email_data: Dict) -> Dict:
        """Process email through all agents"""
        results = {
            'email_id': email_data.get('id', ''),
            'processing_timestamp': datetime.now().isoformat(),
            'status': 'processing'
        }
        
        try:
            # Step 1: Analyze email content
            if 'agent1' in self.agents:
                results['analysis'] = self.analyze_email(email_data)
            
            # Step 2: Research sender
            if 'agent2' in self.agents and email_data.get('sender'):
                results['research'] = self.research_sender(email_data['sender'])
            
            # Step 3: Categorize email
            if 'agent4' in self.agents:
                results['categorization'] = self.categorize_email(email_data)
            
            results['status'] = 'completed'
            
        except Exception as e:
            results['status'] = 'error'
            results['error'] = str(e)
        
        return results

    def batch_process_emails(self, emails: List[Dict]) -> List[Dict]:
        """Process multiple emails through the agent pipeline"""
        results = []
        
        for email in emails:
            result = self.process_email_full(email)
            results.append(result)
        
        return results

    def get_email_categories(self) -> List[Dict]:
        """Get available email categories from Agent 4"""
        if 'agent4' not in self.agents:
            return []
        
        try:
            return self.agents['agent4'].get_categories()
        except Exception as e:
            print(f"Error getting categories: {e}")
            return []

    def generate_personalized_categories(self, profile_data: Optional[Dict] = None) -> List[Dict]:
        """Generate personalized categories using Agent 3"""
        if 'agent3' not in self.agents:
            return []
        
        try:
            return self.agents['agent3'].generate_personalized_categories(profile_data)
        except Exception as e:
            print(f"Error generating categories: {e}")
            return []

    def start_all_agents(self) -> Dict:
        """Start all agents"""
        results = {
            'action': 'start_all_agents',
            'timestamp': datetime.now().isoformat(),
            'results': {}
        }
        
        for agent_id, agent in self.agents.items():
            try:
                agent.status = 'active'
                results['results'][agent_id] = 'started'
            except Exception as e:
                results['results'][agent_id] = f'error: {str(e)}'
        
        self.status = 'active'
        return results

    def stop_all_agents(self) -> Dict:
        """Stop all agents"""
        results = {
            'action': 'stop_all_agents',
            'timestamp': datetime.now().isoformat(),
            'results': {}
        }
        
        for agent_id, agent in self.agents.items():
            try:
                agent.status = 'stopped'
                results['results'][agent_id] = 'stopped'
            except Exception as e:
                results['results'][agent_id] = f'error: {str(e)}'
        
        self.status = 'stopped'
        return results

    def get_system_health(self) -> Dict:
        """Get overall system health"""
        health = {
            'timestamp': datetime.now().isoformat(),
            'overall_status': 'healthy',
            'agents_online': 0,
            'agents_total': len(self.agents),
            'issues': []
        }
        
        for agent_id, agent in self.agents.items():
            try:
                status = agent.get_status()
                if status.get('status') == 'active':
                    health['agents_online'] += 1
                else:
                    health['issues'].append(f"Agent {agent_id} is {status.get('status', 'unknown')}")
            except Exception as e:
                health['issues'].append(f"Agent {agent_id} error: {str(e)}")
        
        if health['agents_online'] < health['agents_total']:
            health['overall_status'] = 'degraded' if health['agents_online'] > 0 else 'critical'
        
        return health

    def upload_linkedin_profile(self, file_path: str) -> Dict:
        """Upload and analyze LinkedIn PDF profile"""
        try:
            if 'linkedin_analyzer' not in self.agents:
                return {
                    'success': False,
                    'error': 'LinkedIn analyzer not available'
                }
            
            linkedin_analyzer = self.agents['linkedin_analyzer']
            result = linkedin_analyzer.process_linkedin_pdf(file_path)
            
            return {
                'success': True,
                'profile_analysis': result,
                'message': 'LinkedIn profile uploaded and analyzed successfully'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error processing LinkedIn profile: {str(e)}'
            }

    def analyze_emails_with_personalization(self, emails: List[Dict], user_id: Optional[int] = None) -> Dict:
        """Analyze emails with LinkedIn personalization and user profile data"""
        try:
            results = {
                'success': True,
                'emails': [],
                'categories': {},
                'priorities': {},
                'personalization_applied': False
            }
            
            # Get user profile data for enhanced personalization
            profile_data = self.get_user_profile_data(user_id)
            
            linkedin_analyzer = self.agents.get('linkedin_analyzer')
            agent1 = self.agents.get('agent1')
            agent4 = self.agents.get('agent4')
            
            # Add user profile to results for debugging
            results['user_profile'] = profile_data
            
            for email in emails:
                email_result = email.copy()
                
                # Enhanced priority analysis with personalization
                if agent1:
                    priority_result = agent1.analyze_email(email)
                    analysis_data = priority_result.get('analysis', {})
                    
                    # Extract priority score - it might be in different formats
                    priority_score = 50  # default
                    if 'priority' in analysis_data:
                        priority_value = analysis_data['priority']
                        if isinstance(priority_value, (int, float)):
                            priority_score = priority_value
                        elif isinstance(priority_value, dict):
                            priority_score = priority_value.get('score', 50)
                    
                    base_priority_dict = {
                        'priority_score': min(10, max(0, priority_score / 10)),  # Convert to 0-10 scale
                        'sort_weight': priority_score,
                        'priority_level': 'medium',
                        'reasoning': analysis_data.get('summary', 'No reasoning provided')
                    }
                    email_result['priority'] = priority_score
                    email_result['priority_reason'] = analysis_data.get('summary', '')
                    
                    # Apply user preferences personalization
                    personalization_boost = 0
                    personalization_reasons = []
                    
                    if profile_data and profile_data.get('preferences'):
                        preferences = profile_data['preferences']
                        subject = email.get('subject', '').lower()
                        sender = email.get('sender', '').lower()
                        body = email.get('body', '').lower()
                        
                        # Check priority keywords
                        priority_keywords = preferences.get('priority_keywords', [])
                        for keyword in priority_keywords:
                            if keyword.lower() in subject or keyword.lower() in body:
                                personalization_boost += 15
                                personalization_reasons.append(f"Contains priority keyword: {keyword}")
                                break
                        
                        # Check important contacts 
                        important_contacts = preferences.get('important_contacts', [])
                        for contact in important_contacts:
                            if contact.lower() in sender:
                                personalization_boost += 20
                                personalization_reasons.append(f"From important contact: {contact}")
                                break
                        
                        # Check work domains
                        work_domains = preferences.get('work_domains', [])
                        for domain in work_domains:
                            if domain.lower() in subject or domain.lower() in body or domain.lower() in sender:
                                personalization_boost += 10
                                personalization_reasons.append(f"Related to work domain: {domain}")
                                break
                    
                    # Apply personalization boost
                    if personalization_boost > 0:
                        email_result['priority'] = min(100, email_result['priority'] + personalization_boost)
                        email_result['personalization_boost'] = personalization_boost
                        email_result['personalization_reasons'] = personalization_reasons
                        results['personalization_applied'] = True
                    
                    # Apply LinkedIn personalization if available
                    if linkedin_analyzer:
                        personalized_priority = linkedin_analyzer.apply_personalization(
                            email, base_priority_dict
                        )
                        email_result['priority'] = personalized_priority.get('sort_weight', email_result['priority'])
                        if personalized_priority.get('personalization_applied', False):
                            results['personalization_applied'] = True
                
                # Enhanced categorization
                if agent4:
                    category_result = agent4.categorize_email(email)
                    email_result['category'] = category_result.get('category', 'General')
                    email_result['category_confidence'] = category_result.get('confidence', 0.5)
                
                results['emails'].append(email_result)
            
            # Sort emails by priority (highest first)
            results['emails'].sort(key=lambda x: x.get('priority', 50), reverse=True)
            
            return results
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error in personalized email analysis: {str(e)}'
            }

    # Orchestrator methods
    def orchestrate_initial_analysis(self) -> Dict:
        """Trigger initial email analysis through orchestrator"""
        if 'orchestrator' in self.agents:
            return self.agents['orchestrator'].orchestrate_initial_analysis()
        else:
            return {'error': 'Orchestrator not available'}

    def process_new_emails_automatically(self) -> Dict:
        """Process new emails automatically through orchestrator"""
        if 'orchestrator' in self.agents:
            return self.agents['orchestrator'].process_new_emails_automatically()
        else:
            return {'error': 'Orchestrator not available'}

    def refresh_email_analysis(self) -> Dict:
        """Manually refresh email analysis"""
        if 'orchestrator' in self.agents:
            return self.agents['orchestrator'].refresh_analysis()
        else:
            return {'error': 'Orchestrator not available'}

    def toggle_auto_processing(self, enabled: bool) -> Dict:
        """Toggle automatic email processing"""
        if 'orchestrator' in self.agents:
            return self.agents['orchestrator'].toggle_auto_processing(enabled)
        else:
            return {'error': 'Orchestrator not available'}

    def get_orchestrator_progress(self) -> Dict:
        """Get current orchestrator processing progress and status"""
        if 'orchestrator' in self.agents:
            return self.agents['orchestrator'].get_progress_status()
        else:
            return {
                'error': 'Orchestrator not available',
                'status': 'error',
                'current_task': 'No orchestrator',
                'progress': 0,
                'total_emails': 0,
                'processed_emails': 0,
                'current_batch': 0,
                'total_batches': 0,
                'recent_activity': ['Orchestrator not initialized']
            }

    def get_cached_analysis_results(self) -> Dict:
        """Get cached analysis results if available, otherwise trigger new analysis"""
        if 'orchestrator' in self.agents:
            orchestrator = self.agents['orchestrator']
            
            # Try to get cached results first
            cached_results = orchestrator.get_cached_results()
            if cached_results:
                return cached_results
            
            # If no cache, trigger new analysis
            return orchestrator.orchestrate_initial_analysis()
        else:
            return {'error': 'Orchestrator not available'}

    def has_recent_analysis(self) -> bool:
        """Check if there's a recent analysis available"""
        if 'orchestrator' in self.agents:
            return self.agents['orchestrator'].has_recent_analysis()
        return False

# Global agent manager instance
agent_manager = AgentManager()
