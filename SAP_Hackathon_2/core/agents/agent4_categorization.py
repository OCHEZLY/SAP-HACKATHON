"""
Agent 4: Email Categorization Agent
Categorizes emails based on content and context
"""

import os
import json
import re
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from .utils import clean_and_parse_json, safe_openai_request, get_openai_json_response
from django.conf import settings
import openai

class EmailCategorizationAgent:
    def __init__(self):
        self.name = "Email Categorization Agent"
        self.status = "active"
        self.config = self._load_config()
        
        # Initialize OpenAI client if API key is available
        if self.config.get('openai_api_key'):
            self.client = openai.OpenAI(api_key=self.config['openai_api_key'])
        else:
            self.client = None
            print("⚠️ OpenAI API key not found. Some features may be limited.")
        
        # Default categories
        self.default_categories = self._load_default_categories()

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
            'temperature': 0.3
        }

    def categorize_email(self, email_data: Dict, custom_categories: Optional[List[Dict]] = None) -> Dict:
        """
        Categorize an email using AI-determined flexible categories
        
        Args:
            email_data: Email data with subject, body, sender, etc.
            custom_categories: Optional custom categories to use
            
        Returns:
            Categorization result with assigned category and confidence
        """
        try:
            result = {
                'email_id': email_data.get('id', ''),
                'categorization_timestamp': datetime.now().isoformat(),
                'status': 'success'
            }
            
            # Use AI for dynamic categorization if available
            if self.client:
                categorization = self._ai_dynamic_categorize(email_data)
            else:
                # Use enhanced fallback with broader categories
                categorization = self._enhanced_rule_based_categorize(email_data)
            
            result.update(categorization)
            return result
            
        except Exception as e:
            return {
                'email_id': email_data.get('id', ''),
                'status': 'error',
                'error': str(e),
                'categorization_timestamp': datetime.now().isoformat()
            }

    def _ai_dynamic_categorize(self, email_data: Dict) -> Dict:
        """Use AI to dynamically determine email categories based on content analysis"""
        try:
            email_text = f"""
            Subject: {email_data.get('subject', '')}
            From: {email_data.get('sender', '')}
            Content: {email_data.get('body', '')[:2000]}
            """
            
            prompt = f"""
            Analyze the following email and categorize it into one of exactly 5 predefined categories.
            Choose the MOST APPROPRIATE category based on the email's primary purpose and content.
            
            Email to analyze:
            {email_text}
            
            AVAILABLE CATEGORIES (choose exactly one):
            1. "Work & Business" - Professional communications, client emails, business operations, work-related tasks
            2. "Financial & Transactions" - Banking, payments, invoices, financial notifications, trading, money transfers
            3. "Personal & Social" - Personal communications, social networks, friends, family, personal interests
            4. "System & Notifications" - Automated messages, system alerts, confirmations, newsletters, updates
            5. "Miscellaneous" - Everything else that doesn't clearly fit the above categories
            
            IMPORTANT: Return your response as a valid JSON object only. Do not include any other text or formatting.
            
            Return a JSON response with exactly this structure:
            {{
                "primary_category": "One of the 5 categories above (exact match)",
                "confidence": 0.8,
                "category_reasoning": "Why this category was chosen",
                "business_domain": "General business area if applicable",
                "action_category": "Response Required|Action Required|FYI Only|Review Required|Approval Needed",
                "relationship_category": "Internal Team|External Client|Vendor/Supplier|Personal|Automated System"
            }}
            
            Choose the category that best represents the email's main purpose and content.
            """
            
            ai_result = get_openai_json_response(
                client=self.client,
                prompt=prompt,
                model=self.config.get('model', 'gpt-3.5-turbo'),
                max_tokens=600,
                temperature=0.3
            )
            
            if not ai_result:
                raise Exception("No valid JSON response from OpenAI API")
            
            # Format the result for consistency
            return {
                'category': ai_result.get('primary_category', 'Miscellaneous'),
                'confidence': ai_result.get('confidence', 0.8),
                'reasoning': ai_result.get('category_reasoning', 'AI-determined category'),
                'business_domain': ai_result.get('business_domain', 'General'),
                'action_category': ai_result.get('action_category', 'FYI Only'),
                'relationship_category': ai_result.get('relationship_category', 'General'),
                'method': 'ai_dynamic_analysis'
            }
            
        except Exception as e:
            print(f"AI dynamic categorization failed: {e}")
            return self._enhanced_rule_based_categorize(email_data)

    def _enhanced_rule_based_categorize(self, email_data: Dict) -> Dict:
        """Enhanced rule-based categorization with broader, more flexible categories"""
        subject = email_data.get('subject', '').lower()
        sender = email_data.get('sender', '').lower()
        body = email_data.get('body', '').lower()
        full_content = f"{subject} {body}"
        
        # Dynamic category mapping with scoring
        category_scores = {}
        reasoning_parts = []
        
        # 5 Predefined Categories with keywords
        predefined_categories = {
            'Work & Business': {
                'keywords': ['project', 'client', 'customer', 'meeting', 'proposal', 'contract', 'business', 'work', 'team', 'manager', 'office', 'company'],
                'weight': 4,
                'domains': ['work', 'business', 'professional']
            },
            'Financial & Transactions': {
                'keywords': ['payment', 'invoice', 'financial', 'bank', 'transaction', 'money', 'transfer', 'trade', 'paypal', 'credit', 'debit', 'deposit'],
                'weight': 4,
                'domains': ['finance', 'banking', 'transactions']
            },
            'Personal & Social': {
                'keywords': ['personal', 'friend', 'family', 'social', 'linkedin', 'facebook', 'instagram', 'connect', 'profile', 'network'],
                'weight': 3,
                'domains': ['personal', 'social', 'networking']
            },
            'System & Notifications': {
                'keywords': ['notification', 'alert', 'system', 'automated', 'newsletter', 'update', 'confirmation', 'security', 'password', 'account'],
                'weight': 2,
                'domains': ['system', 'automated', 'notifications']
            }
        }
        
        # Score each category based on keyword matches
        for category, details in predefined_categories.items():
            score = 0
            matched_keywords = []
            
            for keyword in details['keywords']:
                if keyword in full_content:
                    score += details['weight']
                    matched_keywords.append(keyword)
            
            if score > 0:
                category_scores[category] = {
                    'score': score,
                    'keywords': matched_keywords,
                    'domains': details['domains']
                }
        
        # Determine primary category
        if category_scores:
            primary_category = max(category_scores.keys(), key=lambda k: category_scores[k]['score'])
            confidence = min(1.0, category_scores[primary_category]['score'] / 10)
            matched_keywords = category_scores[primary_category]['keywords']
            business_domains = category_scores[primary_category]['domains']
        else:
            # Default to Miscellaneous if no keywords match
            primary_category = 'Miscellaneous'
            confidence = 0.3
            matched_keywords = []
            business_domains = ['general']
        
        # Determine secondary categories
        secondary_categories = []
        for cat, details in category_scores.items():
            if cat != primary_category and details['score'] >= 2:
                secondary_categories.append(cat)
        secondary_categories = secondary_categories[:2]  # Limit to 2
        
        # Determine urgency category
        urgency_keywords = {
            'Immediate': ['urgent', 'asap', 'immediate', 'emergency', 'critical'],
            'Today': ['today', 'end of day', 'eod', 'by today'],
            'This Week': ['this week', 'by friday', 'weekly'],
            'Low Priority': ['fyi', 'when convenient', 'low priority']
        }
        
        urgency_category = 'Normal'
        for urgency, keywords in urgency_keywords.items():
            if any(keyword in full_content for keyword in keywords):
                urgency_category = urgency
                break
        
        # Determine action category
        if any(word in full_content for word in ['please reply', 'let me know', 'feedback', 'response']):
            action_category = 'Response Required'
        elif any(word in full_content for word in ['action', 'complete', 'finish', 'do', 'implement']):
            action_category = 'Action Required'
        elif any(word in full_content for word in ['review', 'check', 'look at']):
            action_category = 'Review Required'
        elif any(word in full_content for word in ['approve', 'approval', 'sign off']):
            action_category = 'Approval Needed'
        else:
            action_category = 'FYI Only'
        
        # Determine relationship category
        if '@' + email_data.get('sender', '').split('@')[-1] in ['company.com', 'internal.com'] or 'internal' in sender:
            relationship_category = 'Internal Team'
        elif any(word in sender for word in ['client', 'customer']):
            relationship_category = 'External Client'
        elif any(word in sender for word in ['vendor', 'supplier', 'noreply', 'no-reply']):
            relationship_category = 'Vendor/Supplier'
        elif 'personal' in sender or any(domain in sender for domain in ['gmail.com', 'yahoo.com', 'hotmail.com']):
            relationship_category = 'Personal'
        elif 'noreply' in sender or 'automated' in sender:
            relationship_category = 'Automated System'
        else:
            relationship_category = 'External Contact'
        
        return {
            'category': primary_category,
            'secondary_categories': secondary_categories,
            'confidence': confidence,
            'reasoning': f"Categorized as '{primary_category}' based on keywords: {', '.join(matched_keywords[:3])}",
            'subcategory': secondary_categories[0] if secondary_categories else '',
            'business_domain': business_domains[0] if business_domains else 'general',
            'urgency_category': urgency_category,
            'action_category': action_category,
            'relationship_category': relationship_category,
            'method': 'enhanced_rule_based',
            'matched_keywords': matched_keywords,
            'all_categories': {
                'primary': primary_category,
                'secondary': secondary_categories,
                'business_domain': business_domains[0] if business_domains else 'general',
                'urgency': urgency_category,
                'action': action_category,
                'relationship': relationship_category
            }
        }

    def _ai_categorize(self, email_data: Dict, categories: List[Dict]) -> Dict:
        """Use AI to categorize email"""
        try:
            # Prepare email content
            email_text = f"""
            Subject: {email_data.get('subject', '')}
            From: {email_data.get('sender', '')}
            Content: {email_data.get('body', '')[:1000]}
            """
            
            # Prepare categories for AI
            category_descriptions = []
            for i, cat in enumerate(categories):
                category_descriptions.append(
                    f"{i+1}. {cat['name']}: {cat['description']} "
                    f"(Keywords: {', '.join(cat.get('keywords', []))})"
                )
            
            categories_text = "\n".join(category_descriptions)
            
            prompt = f"""
            Analyze this email and categorize it into one of the following categories:

            CATEGORIES:
            {categories_text}

            EMAIL TO CATEGORIZE:
            {email_text}

            Respond with:
            1. Category number and name
            2. Confidence score (0-100)
            3. Matching keywords found
            4. Brief reasoning

            Format: Category: [number]. [name] | Confidence: [score] | Keywords: [list] | Reason: [brief explanation]
            """
            
            ai_response = safe_openai_request(
                client=self.client,
                model=self.config['model'],
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert email categorization system. Analyze emails and assign them to the most appropriate category based on content and context."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=200,
                temperature=0.3
            )
            
            if not ai_response:
                raise Exception("No response from OpenAI API")
            
            ai_response = ai_response.strip()
            return self._parse_ai_categorization(ai_response, categories)
            
        except Exception as e:
            print(f"AI categorization error: {e}")
            return self._rule_based_categorize(email_data, categories)

    def _parse_ai_categorization(self, ai_response: str, categories: List[Dict]) -> Dict:
        """Parse AI categorization response"""
        try:
            # Extract category
            category_match = re.search(r'Category:\s*(\d+)\.\s*([^|]+)', ai_response)
            if category_match:
                category_num = int(category_match.group(1)) - 1
                category_name = category_match.group(2).strip()
                
                if 0 <= category_num < len(categories):
                    assigned_category = categories[category_num]
                else:
                    assigned_category = categories[0]  # Fallback to first category
            else:
                assigned_category = categories[0]  # Fallback
            
            # Extract confidence
            confidence_match = re.search(r'Confidence:\s*(\d+)', ai_response)
            confidence = int(confidence_match.group(1)) if confidence_match else 70
            
            # Extract keywords
            keywords_match = re.search(r'Keywords:\s*([^|]+)', ai_response)
            keywords = []
            if keywords_match:
                keywords_text = keywords_match.group(1).strip()
                keywords = [kw.strip() for kw in keywords_text.split(',')]
            
            # Extract reasoning
            reason_match = re.search(r'Reason:\s*(.+)', ai_response)
            reasoning = reason_match.group(1).strip() if reason_match else "AI-based categorization"
            
            return {
                'assigned_category': assigned_category['name'],
                'confidence_score': confidence / 100.0,
                'matching_keywords': keywords,
                'reasoning': reasoning,
                'method': 'ai_categorization',
                'alternative_categories': self._get_alternative_categories(assigned_category, categories)
            }
            
        except Exception as e:
            print(f"AI response parsing error: {e}")
            return {
                'assigned_category': categories[0]['name'],
                'confidence_score': 0.5,
                'matching_keywords': [],
                'reasoning': 'Fallback categorization',
                'method': 'fallback'
            }

    def _rule_based_categorize(self, email_data: Dict, categories: List[Dict]) -> Dict:
        """Rule-based email categorization"""
        email_text = f"{email_data.get('subject', '')} {email_data.get('body', '')}".lower()
        sender = email_data.get('sender', '').lower()
        
        best_category = None
        best_score = 0
        matching_keywords = []
        
        for category in categories:
            score = 0
            found_keywords = []
            
            # Check keywords in category
            for keyword in category.get('keywords', []):
                keyword_lower = keyword.lower()
                if keyword_lower in email_text:
                    score += 2
                    found_keywords.append(keyword)
                if keyword_lower in sender:
                    score += 1
                    found_keywords.append(keyword)
            
            # Check category-specific rules
            score += self._apply_category_rules(category, email_data)
            
            if score > best_score:
                best_score = score
                best_category = category
                matching_keywords = found_keywords
        
        # Fallback to first category if no matches
        if not best_category:
            best_category = categories[0]
            best_score = 1
        
        # Calculate confidence based on score
        confidence = min(best_score / 10.0, 1.0)  # Normalize to 0-1
        
        return {
            'assigned_category': best_category['name'],
            'confidence_score': confidence,
            'matching_keywords': matching_keywords,
            'reasoning': f"Rule-based categorization (score: {best_score})",
            'method': 'rule_based',
            'alternative_categories': self._get_alternative_categories(best_category, categories)
        }

    def _apply_category_rules(self, category: Dict, email_data: Dict) -> int:
        """Apply specific rules for each category type"""
        category_name = category['name'].lower()
        subject = email_data.get('subject', '').lower()
        sender = email_data.get('sender', '').lower()
        body = email_data.get('body', '').lower()
        
        score = 0
        
        # Urgent/Priority rules
        if 'urgent' in category_name or 'priority' in category_name:
            urgent_indicators = ['urgent', 'asap', 'emergency', 'critical', 'deadline']
            if any(indicator in subject or indicator in body for indicator in urgent_indicators):
                score += 5
        
        # Meeting rules
        if 'meeting' in category_name or 'calendar' in category_name:
            meeting_indicators = ['meeting', 'call', 'appointment', 'schedule', 'invite']
            if any(indicator in subject for indicator in meeting_indicators):
                score += 4
        
        # Financial rules
        if 'financial' in category_name or 'payment' in category_name:
            financial_indicators = ['invoice', 'payment', 'bill', 'receipt', 'transaction']
            if any(indicator in subject or indicator in body for indicator in financial_indicators):
                score += 4
        
        # Newsletter/Marketing rules
        if 'newsletter' in category_name or 'marketing' in category_name:
            marketing_indicators = ['unsubscribe', 'newsletter', 'promotion', 'deal', 'offer']
            if any(indicator in body for indicator in marketing_indicators):
                score += 3
        
        # Social media rules
        if 'social' in category_name:
            social_domains = ['facebook', 'twitter', 'linkedin', 'instagram', 'youtube']
            if any(domain in sender for domain in social_domains):
                score += 4
        
        # Project management rules
        if 'project' in category_name:
            project_indicators = ['project', 'task', 'milestone', 'deadline', 'deliverable']
            if any(indicator in subject or indicator in body for indicator in project_indicators):
                score += 3
        
        return score

    def _get_alternative_categories(self, assigned_category: Dict, all_categories: List[Dict]) -> List[str]:
        """Get alternative categories that could also apply"""
        alternatives = []
        
        for category in all_categories:
            if category['name'] != assigned_category['name']:
                # Check for keyword overlap
                assigned_keywords = set(keyword.lower() for keyword in assigned_category.get('keywords', []))
                category_keywords = set(keyword.lower() for keyword in category.get('keywords', []))
                
                overlap = len(assigned_keywords.intersection(category_keywords))
                if overlap > 0:
                    alternatives.append(category['name'])
        
        return alternatives[:3]  # Return top 3 alternatives

    def _load_default_categories(self) -> List[Dict]:
        """Load default email categories"""
        return [
            {
                'name': 'Urgent Communications',
                'description': 'Time-sensitive emails requiring immediate attention',
                'keywords': ['urgent', 'asap', 'emergency', 'critical', 'deadline', 'immediate'],
                'priority': 10
            },
            {
                'name': 'Meeting Requests',
                'description': 'Calendar invites and meeting-related communications',
                'keywords': ['meeting', 'calendar', 'invite', 'appointment', 'schedule', 'call'],
                'priority': 8
            },
            {
                'name': 'Project Communications',
                'description': 'Project updates, tasks, and deliverables',
                'keywords': ['project', 'task', 'milestone', 'deliverable', 'status', 'update'],
                'priority': 7
            },
            {
                'name': 'Financial & Billing',
                'description': 'Invoices, payments, and financial communications',
                'keywords': ['invoice', 'payment', 'bill', 'receipt', 'financial', 'transaction'],
                'priority': 8
            },
            {
                'name': 'Customer Support',
                'description': 'Customer service and support communications',
                'keywords': ['support', 'help', 'issue', 'problem', 'ticket', 'customer'],
                'priority': 6
            },
            {
                'name': 'Newsletters & Updates',
                'description': 'Newsletters, news updates, and informational content',
                'keywords': ['newsletter', 'news', 'update', 'announcement', 'digest'],
                'priority': 3
            },
            {
                'name': 'Social & Networking',
                'description': 'Social media notifications and networking communications',
                'keywords': ['linkedin', 'facebook', 'twitter', 'network', 'connection'],
                'priority': 4
            },
            {
                'name': 'Shopping & Commerce',
                'description': 'Online shopping, orders, and e-commerce communications',
                'keywords': ['order', 'shipping', 'delivery', 'purchase', 'cart', 'shop'],
                'priority': 5
            },
            {
                'name': 'Travel & Events',
                'description': 'Travel bookings, event invitations, and related communications',
                'keywords': ['travel', 'flight', 'hotel', 'event', 'conference', 'booking'],
                'priority': 6
            },
            {
                'name': 'Personal Communications',
                'description': 'Personal emails from friends and family',
                'keywords': ['personal', 'family', 'friend', 'birthday', 'vacation'],
                'priority': 5
            },
            {
                'name': 'Marketing & Promotions',
                'description': 'Promotional emails and marketing communications',
                'keywords': ['promotion', 'deal', 'offer', 'discount', 'sale', 'marketing'],
                'priority': 2
            },
            {
                'name': 'System Notifications',
                'description': 'Automated system notifications and alerts',
                'keywords': ['notification', 'alert', 'system', 'automated', 'no-reply'],
                'priority': 3
            }
        ]

    def get_categories(self) -> List[Dict]:
        """Get current email categories"""
        return self.default_categories

    def add_custom_category(self, category_data: Dict) -> Dict:
        """Add a new custom category"""
        try:
            new_category = {
                'name': category_data['name'],
                'description': category_data.get('description', ''),
                'keywords': category_data.get('keywords', []),
                'priority': category_data.get('priority', 5)
            }
            
            # Check if category already exists
            existing_names = [cat['name'] for cat in self.default_categories]
            if new_category['name'] in existing_names:
                return {
                    'status': 'error',
                    'message': 'Category already exists'
                }
            
            self.default_categories.append(new_category)
            
            return {
                'status': 'success',
                'message': 'Category added successfully',
                'category': new_category
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }

    def batch_categorize_emails(self, emails: List[Dict]) -> List[Dict]:
        """Categorize multiple emails in batch"""
        results = []
        
        for email in emails:
            result = self.categorize_email(email)
            results.append(result)
        
        return results

    def get_status(self) -> Dict:
        """Get current agent status"""
        return {
            'name': self.name,
            'status': self.status,
            'categories_available': len(self.default_categories),
            'capabilities': [
                'Email categorization',
                'Custom category creation',
                'Batch email processing',
                'AI-powered analysis',
                'Rule-based fallback'
            ],
            'last_activity': datetime.now().isoformat()
        }

    def test_agent(self) -> Dict:
        """Test agent functionality"""
        test_email = {
            'id': 'test_004',
            'subject': 'Urgent: Payment Required for Invoice #12345',
            'sender': 'billing@company.com',
            'body': 'Your payment for invoice #12345 is now overdue. Please process payment immediately to avoid service interruption.',
            'date': datetime.now().isoformat()
        }
        
        try:
            result = self.categorize_email(test_email)
            result['test_status'] = 'passed'
            return result
        except Exception as e:
            return {
                'test_status': 'failed',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
