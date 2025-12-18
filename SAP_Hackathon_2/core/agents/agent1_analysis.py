"""
Agent 1: Email Analysis Agent
Handles email data processing, cleaning, and basic analysis
"""

import os
import json
import re
from datetime import datetime
from typing import Dict, List, Optional
from .utils import clean_and_parse_json, safe_openai_request, get_openai_json_response
from django.conf import settings
import openai

class EmailAnalysisAgent:
    def __init__(self):
        self.name = "Email Analysis Agent"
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

    def analyze_email(self, email_data: Dict) -> Dict:
        """
        Analyze email content for sentiment, importance, and key information
        
        Args:
            email_data: Email data with subject, sender, body, etc.
            
        Returns:
            Analysis results including sentiment, keywords, priority
        """
        try:
            result = {
                'email_id': email_data.get('id', ''),
                'analysis_timestamp': datetime.now().isoformat(),
                'status': 'success',
                'sentiment': self._analyze_sentiment(email_data),
                'priority': self._determine_priority(email_data),
                'keywords': self._extract_keywords(email_data),
                'summary': self._generate_summary(email_data),
                'action_required': self._detect_action_required(email_data),
                'category_hints': self._suggest_categories(email_data)
            }
            
            return result
            
        except Exception as e:
            return {
                'email_id': email_data.get('id', ''),
                'status': 'error',
                'error': str(e),
                'analysis_timestamp': datetime.now().isoformat()
            }

    def _analyze_sentiment(self, email_data: Dict) -> Dict:
        """Analyze email sentiment"""
        text = f"{email_data.get('subject', '')} {email_data.get('body', '')}"
        
        if not self.client or not text.strip():
            return {'sentiment': 'neutral', 'confidence': 0.5, 'method': 'default'}
        
        try:
            response = self.client.chat.completions.create(
                model=self.config['model'],
                messages=[
                    {
                        "role": "system",
                        "content": "Analyze the sentiment of the email content. Respond with only: positive, negative, or neutral, followed by a confidence score (0-1)."
                    },
                    {
                        "role": "user",
                        "content": text[:1000]  # Limit text length
                    }
                ],
                max_tokens=50,
                temperature=0.3
            )
            
            result_content = response.choices[0].message.content if response.choices[0].message.content else "neutral"
            result = result_content.strip().lower()
            
            # Parse result
            if 'positive' in result:
                sentiment = 'positive'
            elif 'negative' in result:
                sentiment = 'negative'
            else:
                sentiment = 'neutral'
            
            # Extract confidence if present
            confidence_match = re.search(r'(\d+\.?\d*)', result)
            confidence = float(confidence_match.group(1)) if confidence_match else 0.7
            
            return {
                'sentiment': sentiment,
                'confidence': min(confidence, 1.0),
                'method': 'ai_analysis'
            }
            
        except Exception as e:
            print(f"Sentiment analysis error: {e}")
            return {'sentiment': 'neutral', 'confidence': 0.5, 'method': 'fallback'}

    def _determine_priority(self, email_data: Dict) -> Dict:
        """Determine email priority with enhanced AI analysis and sorting support"""
        subject = email_data.get('subject', '').lower()
        sender = email_data.get('sender', '').lower()
        body = email_data.get('body', '').lower()
        full_content = f"{subject} {body}"
        
        # Use OpenAI for enhanced priority analysis if available
        if self.client:
            try:
                prompt = f"""
                Analyze the following email and determine its priority level with detailed assessment.
                Consider urgency indicators, deadlines, importance markers, business impact, and time sensitivity.
                
                Subject: {email_data.get('subject', '')}
                Sender: {email_data.get('sender', '')}
                Content: {body[:1500]}
                
                PRIORITY RULES:
                - AUTOMATED EMAILS WITH ACTION: System/automated emails that require user action (password resets, approvals, payments due, confirmations needed) should be HIGH PRIORITY
                - AUTOMATED EMAILS WITHOUT ACTION: System/automated emails that are purely informational (newsletters, notifications, confirmations) should be LOW PRIORITY
                - HUMAN EMAILS: Personal/business emails from real people should be prioritized based on content and sender importance
                - BUSINESS IMPACT: Financial, legal, client-related matters are typically high priority  
                - EVALUATE DEADLINES: Time-sensitive content should increase priority
                - ASSESS SENDER IMPORTANCE: Executive, client, or critical business contacts increase priority
                
                IMPORTANT: For automated emails, determine if USER ACTION is required:
                - ACTION REQUIRED automated emails (password reset, payment due, approval needed, confirm registration): HIGH priority
                - NO ACTION automated emails (newsletters, status updates, marketing): LOW priority
                
                Return a JSON response with:
                - priority_level: "critical", "high", "medium", or "low"
                - priority_score: number from 1-10 (10 being most urgent)
                - urgency_indicators: list of specific words/phrases that indicate urgency
                - business_impact: "high", "medium", or "low"
                - recommended_response_time: suggested response timeframe (e.g., "within 1 hour", "same day", "within 2 days")
                - deadline_detected: any specific deadlines mentioned
                - action_required: whether immediate action is needed (true/false)
                - stakeholders: importance level of people involved ("executive", "client", "team", "general")
                - email_type: "automated", "informational", "actionable", "personal", "business"
                - reasoning: detailed explanation of the priority assessment (mention if automated email requires action)
                - sort_weight: numerical weight for sorting (1-100, higher = more urgent)
                """
                
                result = get_openai_json_response(
                    client=self.client,
                    prompt=prompt,
                    model=self.config.get('model', 'gpt-3.5-turbo'),
                    max_tokens=800,
                    temperature=0.2
                )
                
                if not result:
                    raise Exception("No valid JSON response from OpenAI API")
                
                # Ensure sort_weight is properly calculated
                if 'sort_weight' not in result:
                    priority_weights = {"critical": 90, "high": 70, "medium": 40, "low": 10}
                    base_weight = priority_weights.get(result.get('priority_level', 'low'), 10)
                    score_bonus = result.get('priority_score', 1) * 2
                    result['sort_weight'] = min(100, base_weight + score_bonus)
                
                return result
                
            except Exception as e:
                print(f"OpenAI priority analysis failed: {e}")
        
        # Enhanced fallback priority detection with sorting weights
        priority_score = 1
        reasons = []
        urgency_indicators = []
        deadline_detected = None
        stakeholder_level = "general"
        email_type = "business"
        
        # Critical priority keywords with weights
        critical_keywords = {
            'urgent': 4, 'asap': 4, 'immediate': 4, 'emergency': 5, 'critical': 4,
            'deadline today': 5, 'due today': 5, 'overdue': 5, 'escalation': 4
        }
        
        high_keywords = {
            'important': 3, 'priority': 3, 'deadline': 3, 'time-sensitive': 3,
            'please review': 2, 'needs approval': 3, 'action required': 3,
            'meeting today': 3, 'conference call': 2, 'client meeting': 3
        }
        
        medium_keywords = {
            'fyi': 1, 'update': 1, 'meeting': 2, 'follow up': 2, 'reminder': 2,
            'please confirm': 2, 'when possible': 1, 'at your convenience': 1
        }
        
        # Check for critical indicators
        for keyword, weight in critical_keywords.items():
            if keyword in full_content:
                priority_score = max(priority_score, 4 + (weight - 3))
                reasons.append(f"Contains critical keyword: {keyword}")
                urgency_indicators.append(keyword)
                email_type = "actionable"
        
        # Check for high priority indicators  
        for keyword, weight in high_keywords.items():
            if keyword in full_content:
                priority_score = max(priority_score, 3 + (weight - 2))
                reasons.append(f"Contains high priority keyword: {keyword}")
                urgency_indicators.append(keyword)
                email_type = "actionable"
        
        # Check for medium priority indicators
        for keyword, weight in medium_keywords.items():
            if keyword in full_content:
                priority_score = max(priority_score, 2 + weight)
                if weight > 1:
                    reasons.append(f"Contains priority keyword: {keyword}")
                    urgency_indicators.append(keyword)
        
        # Deadline detection with regex
        import re
        date_patterns = [
            r'by (\w+day|\w+\s\d{1,2})',
            r'due (\w+day|\w+\s\d{1,2})',
            r'deadline (\w+day|\w+\s\d{1,2})',
            r'by (\d{1,2}:\d{2})',
            r'before (\d{1,2}\s[ap]m)'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, full_content)
            if match:
                deadline_detected = match.group(1)
                priority_score += 1
                reasons.append(f"Deadline detected: {deadline_detected}")
                urgency_indicators.append(f"deadline: {deadline_detected}")
                break
        
        # Important sender analysis
        if any(title in sender for title in ['ceo@', 'president@', 'director@', 'vp@']):
            priority_score = max(priority_score, 4)
            stakeholder_level = "executive"
            reasons.append("Executive-level sender")
        elif any(word in sender for word in ['client', 'customer', 'partner']):
            priority_score = max(priority_score, 3)
            stakeholder_level = "client" 
            reasons.append("Client/customer sender")
        elif any(word in sender for word in ['manager', 'supervisor', 'lead']):
            priority_score = max(priority_score, 3)
            stakeholder_level = "team"
            reasons.append("Management sender")
        
        # Business critical content
        if any(word in full_content for word in ['invoice', 'payment', 'contract', 'proposal', 'budget']):
            priority_score = max(priority_score, 3)
            reasons.append("Business critical content")
        
        # Time-sensitive meetings
        if any(word in subject for word in ['meeting', 'conference', 'call']) and any(word in full_content for word in ['today', 'tomorrow', 'urgent']):
            priority_score = max(priority_score, 4)
            reasons.append("Time-sensitive meeting")
        
        # Determine final priority level and sort weight
        if priority_score >= 5:
            priority_level = "critical"
            sort_weight = 85 + min(15, (priority_score - 5) * 3)
            response_time = "within 1 hour"
        elif priority_score >= 4:
            priority_level = "high"
            sort_weight = 60 + min(25, (priority_score - 4) * 5)
            response_time = "same day"
        elif priority_score >= 3:
            priority_level = "medium"  
            sort_weight = 30 + min(30, (priority_score - 3) * 10)
            response_time = "within 2 days"
        else:
            priority_level = "low"
            sort_weight = 5 + min(25, priority_score * 8)
            response_time = "when convenient"
        
        return {
            'priority_level': priority_level,
            'priority_score': int(priority_score),
            'urgency_indicators': urgency_indicators[:5],  # Limit to top 5
            'business_impact': "high" if priority_score >= 4 else "medium" if priority_score >= 3 else "low",
            'recommended_response_time': response_time,
            'deadline_detected': deadline_detected,
            'action_required': priority_score >= 3,
            'stakeholders': stakeholder_level,
            'email_type': email_type,
            'reasoning': f"Priority based on {len(reasons)} factors: {', '.join(reasons[:3])}",
            'sort_weight': int(sort_weight),
            'reasons': reasons
        }

    def _extract_keywords(self, email_data: Dict) -> List[str]:
        """Extract key terms from email content"""
        text = f"{email_data.get('subject', '')} {email_data.get('body', '')}"
        
        # Simple keyword extraction (can be enhanced with NLP)
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
        
        # Filter out common words
        stop_words = {'the', 'and', 'you', 'for', 'are', 'with', 'this', 'that', 'from', 'will', 'have', 'can', 'was', 'but', 'not', 'all', 'any', 'had', 'she', 'his', 'her', 'which', 'more', 'one', 'our', 'out', 'day', 'get', 'use', 'man', 'new', 'now', 'way', 'may', 'say'}
        
        keywords = [word for word in words if word not in stop_words and len(word) > 3]
        
        # Count frequency and return top keywords
        keyword_freq = {}
        for keyword in keywords:
            keyword_freq[keyword] = keyword_freq.get(keyword, 0) + 1
        
        # Return top 10 keywords sorted by frequency
        top_keywords = sorted(keyword_freq.items(), key=lambda x: x[1], reverse=True)[:10]
        return [keyword for keyword, freq in top_keywords]

    def _generate_summary(self, email_data: Dict) -> str:
        """Generate a brief summary of the email"""
        subject = email_data.get('subject', '')
        body = email_data.get('body', '')
        
        if not self.client:
            # Simple fallback summary
            return f"Email about: {subject}" if subject else "Email content summary"
        
        try:
            text = f"Subject: {subject}\n\nContent: {body[:500]}"  # Limit content
            
            response = self.client.chat.completions.create(
                model=self.config['model'],
                messages=[
                    {
                        "role": "system",
                        "content": "Generate a brief 1-2 sentence summary of this email content."
                    },
                    {
                        "role": "user",
                        "content": text
                    }
                ],
                max_tokens=100,
                temperature=0.5
            )
            
            content = response.choices[0].message.content if response.choices[0].message.content else ""
            return content.strip()
            
        except Exception as e:
            print(f"Summary generation error: {e}")
            return f"Email about: {subject}" if subject else "Email content summary"

    def _detect_action_required(self, email_data: Dict) -> Dict:
        """Detect if the email requires any action from the user"""
        text = f"{email_data.get('subject', '')} {email_data.get('body', '')}".lower()
        
        action_indicators = {
            'reply_required': ['please reply', 'let me know', 'what do you think', 'your thoughts', 'feedback'],
            'meeting_required': ['schedule', 'meeting', 'call', 'appointment'],
            'document_required': ['please send', 'attach', 'document', 'file'],
            'payment_required': ['payment', 'invoice', 'bill', 'due'],
            'review_required': ['review', 'check', 'approve', 'confirm']
        }
        
        detected_actions = []
        for action_type, keywords in action_indicators.items():
            if any(keyword in text for keyword in keywords):
                detected_actions.append(action_type)
        
        return {
            'requires_action': len(detected_actions) > 0,
            'action_types': detected_actions,
            'urgency': 'high' if any(word in text for word in ['urgent', 'asap', 'immediately']) else 'normal'
        }

    def _suggest_categories(self, email_data: Dict) -> List[str]:
        """Suggest potential categories for the email"""
        subject = email_data.get('subject', '').lower()
        sender = email_data.get('sender', '').lower()
        body = email_data.get('body', '').lower()
        
        categories = []
        
        # Work-related
        if any(word in subject or word in body for word in ['meeting', 'project', 'work', 'business', 'office']):
            categories.append('work')
        
        # Personal
        if any(word in subject or word in body for word in ['family', 'friend', 'personal', 'birthday']):
            categories.append('personal')
        
        # Financial
        if any(word in subject or word in body for word in ['payment', 'invoice', 'bank', 'finance']):
            categories.append('financial')
        
        # Shopping/Commerce
        if any(word in subject or word in body for word in ['order', 'shipping', 'purchase', 'receipt']):
            categories.append('commerce')
        
        # Notifications
        if any(word in subject for word in ['notification', 'alert', 'reminder', 'update']):
            categories.append('notifications')
        
        # Social
        if any(domain in sender for domain in ['facebook', 'twitter', 'linkedin', 'instagram']):
            categories.append('social')
        
        return categories if categories else ['general']

    def get_status(self) -> Dict:
        """Get current agent status"""
        return {
            'name': self.name,
            'status': self.status,
            'capabilities': [
                'Email sentiment analysis',
                'Priority detection',
                'Keyword extraction',
                'Content summarization',
                'Action detection',
                'Category suggestions'
            ],
            'last_activity': datetime.now().isoformat()
        }

    def test_agent(self) -> Dict:
        """Test agent functionality"""
        test_email = {
            'id': 'test_001',
            'subject': 'Urgent: Project deadline tomorrow',
            'sender': 'manager@company.com',
            'body': 'Hi, we need to review the project proposal by tomorrow. Please send your feedback ASAP. This is critical for our client meeting.',
            'date': datetime.now().isoformat()
        }
        
        try:
            result = self.analyze_email(test_email)
            result['test_status'] = 'passed'
            return result
        except Exception as e:
            return {
                'test_status': 'failed',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
