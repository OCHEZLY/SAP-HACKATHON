"""
Agent 2: Research Agent
Handles external research and information gathering
"""

import os
import json
import requests
from datetime import datetime
from typing import Dict, List, Optional
from django.conf import settings
import openai

class ResearchAgent:
    def __init__(self):
        self.name = "Research Agent"
        self.status = "active"
        self.config = self._load_config()
        
        # Initialize OpenAI client if API key is available
        if self.config.get('openai_api_key'):
            self.client = openai.OpenAI(api_key=self.config['openai_api_key'])
        else:
            self.client = None
            print("⚠️ OpenAI API key not found. Some features may be limited.")

    def _load_config(self) -> Dict:
        """Load configuration for the agent"""
        try:
            config_path = os.path.join(settings.BASE_DIR, 'core', 'agents', 'config.json')
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Config load error: {e}")
        
        # Default config
        return {
            'openai_api_key': os.getenv('OPENAI_API_KEY', ''),
            'model': 'gpt-3.5-turbo',
            'max_tokens': 4096,
            'temperature': 0.7
        }

    def research_sender(self, sender_email: str, sender_name: Optional[str] = None) -> Dict:
        """
        Research information about an email sender
        
        Args:
            sender_email: Email address of the sender
            sender_name: Optional name of the sender
            
        Returns:
            Research results including company info, professional background
        """
        try:
            result = {
                'sender_email': sender_email,
                'sender_name': sender_name,
                'research_timestamp': datetime.now().isoformat(),
                'status': 'success',
                'company_info': self._research_company(sender_email),
                'professional_info': self._research_professional_background(sender_email, sender_name or ''),
                'social_presence': self._research_social_presence(sender_email, sender_name or ''),
                'domain_info': self._analyze_email_domain(sender_email),
                'risk_assessment': self._assess_sender_risk(sender_email)
            }
            
            return result
            
        except Exception as e:
            return {
                'sender_email': sender_email,
                'status': 'error',
                'error': str(e),
                'research_timestamp': datetime.now().isoformat()
            }

    def research_topic(self, topic: str, context: Optional[str] = None) -> Dict:
        """
        Research a specific topic mentioned in emails
        
        Args:
            topic: The topic to research
            context: Additional context for the research
            
        Returns:
            Research results about the topic
        """
        try:
            if not self.client:
                return {
                    'topic': topic,
                    'status': 'limited',
                    'summary': f"Research capability limited. Topic: {topic}",
                    'research_timestamp': datetime.now().isoformat()
                }
            
            # Use AI to research the topic
            research_prompt = f"""
            Research the following topic and provide a concise summary:
            
            Topic: {topic}
            Context: {context if context else 'General business context'}
            
            Please provide:
            1. Brief explanation of the topic
            2. Current relevance or trends
            3. Key players or companies involved
            4. Potential business implications
            
            Keep the response concise and factual.
            """
            
            response = self.client.chat.completions.create(
                model=self.config['model'],
                messages=[
                    {
                        "role": "system",
                        "content": "You are a research assistant. Provide accurate, concise information about topics. Use your knowledge cutoff date and indicate if information might be outdated."
                    },
                    {
                        "role": "user",
                        "content": research_prompt
                    }
                ],
                max_tokens=500,
                temperature=0.3
            )
            
            research_content = response.choices[0].message.content
            if research_content:
                research_content = research_content.strip()
            
            return {
                'status': 'success',
                'topic': topic,
                'context': context,
                'research_findings': research_content or '',
                'key_points': self._extract_key_points(research_content or ''),
                'research_timestamp': datetime.now().isoformat(),
                'method': 'ai_research'
            }
            
        except Exception as e:
            return {
                'topic': topic,
                'status': 'error',
                'error': str(e),
                'research_timestamp': datetime.now().isoformat()
            }

    def _research_company(self, sender_email: str) -> Dict:
        """Research company information based on email domain"""
        domain = sender_email.split('@')[-1] if '@' in sender_email else ''
        
        if not domain or domain in ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com']:
            return {'type': 'personal_email', 'company': None, 'industry': None}
        
        # Basic domain analysis
        company_info = {
            'domain': domain,
            'type': 'business_email',
            'estimated_company': domain.replace('.com', '').replace('.org', '').title(),
            'industry': 'Unknown',
            'size': 'Unknown'
        }
        
        # Known company domains
        known_companies = {
            'google.com': {'name': 'Google', 'industry': 'Technology', 'size': 'Large'},
            'microsoft.com': {'name': 'Microsoft', 'industry': 'Technology', 'size': 'Large'},
            'apple.com': {'name': 'Apple', 'industry': 'Technology', 'size': 'Large'},
            'amazon.com': {'name': 'Amazon', 'industry': 'E-commerce/Cloud', 'size': 'Large'},
            'facebook.com': {'name': 'Meta', 'industry': 'Social Media', 'size': 'Large'},
            'linkedin.com': {'name': 'LinkedIn', 'industry': 'Professional Networks', 'size': 'Large'}
        }
        
        if domain in known_companies:
            company_info.update(known_companies[domain])
        
        return company_info

    def _research_professional_background(self, sender_email: str, sender_name: str) -> Dict:
        """Research professional background of sender"""
        # This would typically integrate with LinkedIn API or similar
        # For now, return basic analysis
        
        return {
            'profile_found': False,
            'professional_title': 'Unknown',
            'company': 'Unknown',
            'experience_level': 'Unknown',
            'industry': 'Unknown',
            'note': 'Professional background research requires LinkedIn API integration'
        }

    def _research_social_presence(self, sender_email: str, sender_name: str) -> Dict:
        """Research social media presence"""
        # Basic social presence analysis
        
        return {
            'platforms_found': [],
            'professional_presence': 'Unknown',
            'social_activity': 'Unknown',
            'note': 'Social presence research requires API integrations'
        }

    def _analyze_email_domain(self, sender_email: str) -> Dict:
        """Analyze the email domain for security and legitimacy"""
        domain = sender_email.split('@')[-1] if '@' in sender_email else ''
        
        domain_info = {
            'domain': domain,
            'type': 'unknown',
            'reputation': 'unknown',
            'security_flags': []
        }
        
        # Check for common personal email providers
        personal_domains = ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'aol.com']
        if domain in personal_domains:
            domain_info.update({
                'type': 'personal',
                'reputation': 'good',
                'provider': domain
            })
        
        # Check for suspicious patterns
        suspicious_patterns = [
            'tempmail', 'guerrillamail', '10minutemail', 'mailinator'
        ]
        
        if any(pattern in domain for pattern in suspicious_patterns):
            domain_info['security_flags'].append('temporary_email')
            domain_info['reputation'] = 'suspicious'
        
        # Check for typosquatting (basic check)
        legit_domains = ['google.com', 'microsoft.com', 'apple.com', 'amazon.com']
        for legit_domain in legit_domains:
            if self._is_similar_domain(domain, legit_domain) and domain != legit_domain:
                domain_info['security_flags'].append('possible_typosquatting')
                domain_info['reputation'] = 'suspicious'
        
        return domain_info

    def _is_similar_domain(self, domain1: str, domain2: str) -> bool:
        """Check if domains are suspiciously similar"""
        # Simple similarity check (can be enhanced)
        if len(domain1) != len(domain2):
            return False
        
        differences = sum(c1 != c2 for c1, c2 in zip(domain1, domain2))
        return differences <= 2  # Allow up to 2 character differences

    def _assess_sender_risk(self, sender_email: str) -> Dict:
        """Assess risk level of sender"""
        domain = sender_email.split('@')[-1] if '@' in sender_email else ''
        
        risk_score = 0
        risk_factors = []
        
        # High risk domains
        high_risk_patterns = [
            'tempmail', 'guerrillamail', '10minutemail', 'mailinator',
            'spam', 'fake', 'scam'
        ]
        
        for pattern in high_risk_patterns:
            if pattern in domain:
                risk_score += 50
                risk_factors.append(f"High-risk domain pattern: {pattern}")
        
        # Suspicious TLDs
        suspicious_tlds = ['.tk', '.ml', '.ga', '.cf']
        if any(domain.endswith(tld) for tld in suspicious_tlds):
            risk_score += 30
            risk_factors.append("Suspicious top-level domain")
        
        # Very new or short domains
        if len(domain) < 5:
            risk_score += 20
            risk_factors.append("Very short domain name")
        
        # Determine risk level
        if risk_score >= 70:
            risk_level = 'high'
        elif risk_score >= 40:
            risk_level = 'medium'
        elif risk_score >= 20:
            risk_level = 'low'
        else:
            risk_level = 'minimal'
        
        return {
            'risk_level': risk_level,
            'risk_score': risk_score,
            'risk_factors': risk_factors,
            'recommendation': self._get_risk_recommendation(risk_level)
        }

    def _get_risk_recommendation(self, risk_level: str) -> str:
        """Get recommendation based on risk level"""
        recommendations = {
            'minimal': 'Sender appears safe to interact with.',
            'low': 'Exercise normal caution when responding.',
            'medium': 'Verify sender identity before sharing sensitive information.',
            'high': 'High risk sender. Avoid clicking links or sharing information.'
        }
        return recommendations.get(risk_level, 'Unknown risk level')

    def _extract_key_points(self, text: str) -> List[str]:
        """Extract key points from research text"""
        # Simple key point extraction
        sentences = text.split('.')
        key_points = []
        
        for sentence in sentences[:5]:  # Take first 5 sentences
            sentence = sentence.strip()
            if len(sentence) > 20:  # Filter out very short sentences
                key_points.append(sentence)
        
        return key_points

    def get_status(self) -> Dict:
        """Get current agent status"""
        return {
            'name': self.name,
            'status': self.status,
            'capabilities': [
                'Sender research',
                'Company information lookup',
                'Domain analysis',
                'Risk assessment',
                'Topic research',
                'Professional background analysis'
            ],
            'last_activity': datetime.now().isoformat()
        }

    def test_agent(self) -> Dict:
        """Test agent functionality"""
        test_email = 'test@google.com'
        
        try:
            result = self.research_sender(test_email)
            result['test_status'] = 'passed'
            return result
        except Exception as e:
            return {
                'test_status': 'failed',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
