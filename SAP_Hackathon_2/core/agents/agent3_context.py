"""
Agent 3: Context Database Agent
Manages LinkedIn profiles and context data for email categorization
"""

import os
import json
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from django.conf import settings
import openai

class ContextDatabaseAgent:
    def __init__(self):
        self.name = "Context Database Agent"
        self.status = "active"
        self.config = self._load_config()
        self.db_path = os.path.join(settings.BASE_DIR, 'core', 'agents', 'context.db')
        
        # Initialize OpenAI client if API key is available
        if self.config.get('openai_api_key'):
            self.client = openai.OpenAI(api_key=self.config['openai_api_key'])
        else:
            self.client = None
            print("⚠️ OpenAI API key not found. Some features may be limited.")
        
        # Initialize database
        self._setup_database()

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

    def _setup_database(self):
        """Initialize the context database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create tables
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS linkedin_profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE,
                    name TEXT,
                    title TEXT,
                    company TEXT,
                    industry TEXT,
                    location TEXT,
                    connections INTEGER,
                    experience TEXT,
                    skills TEXT,
                    interests TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS semantic_contexts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_email TEXT,
                    context_type TEXT,
                    content TEXT,
                    importance REAL,
                    source TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (profile_email) REFERENCES linkedin_profiles (email)
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS email_categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category_name TEXT UNIQUE,
                    description TEXT,
                    keywords TEXT,
                    context_sources TEXT,
                    priority INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"Database setup error: {e}")

    def store_linkedin_profile(self, profile_data: Dict) -> Dict:
        """
        Store LinkedIn profile information
        
        Args:
            profile_data: LinkedIn profile information
            
        Returns:
            Storage result
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Insert or update profile
            cursor.execute('''
                INSERT OR REPLACE INTO linkedin_profiles 
                (email, name, title, company, industry, location, connections, experience, skills, interests, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                profile_data.get('email', ''),
                profile_data.get('name', ''),
                profile_data.get('title', ''),
                profile_data.get('company', ''),
                profile_data.get('industry', ''),
                profile_data.get('location', ''),
                profile_data.get('connections', 0),
                json.dumps(profile_data.get('experience', [])),
                json.dumps(profile_data.get('skills', [])),
                json.dumps(profile_data.get('interests', [])),
                datetime.now().isoformat()
            ))
            
            profile_id = cursor.lastrowid
            
            # Extract and store semantic contexts
            contexts = self._extract_semantic_contexts(profile_data)
            for context in contexts:
                cursor.execute('''
                    INSERT INTO semantic_contexts 
                    (profile_email, context_type, content, importance, source)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    profile_data.get('email', ''),
                    context['type'],
                    context['content'],
                    context['importance'],
                    context['source']
                ))
            
            conn.commit()
            conn.close()
            
            return {
                'status': 'success',
                'profile_id': profile_id,
                'contexts_stored': len(contexts),
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def get_profile_context(self, email: str) -> Dict:
        """
        Retrieve profile context for an email address
        
        Args:
            email: Email address to look up
            
        Returns:
            Profile context information
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get profile
            cursor.execute('''
                SELECT * FROM linkedin_profiles WHERE email = ?
            ''', (email,))
            
            profile_row = cursor.fetchone()
            
            if not profile_row:
                conn.close()
                return {
                    'status': 'not_found',
                    'email': email,
                    'message': 'No profile found for this email'
                }
            
            # Convert to dictionary
            columns = [description[0] for description in cursor.description]
            profile = dict(zip(columns, profile_row))
            
            # Get semantic contexts
            cursor.execute('''
                SELECT context_type, content, importance, source 
                FROM semantic_contexts 
                WHERE profile_email = ?
                ORDER BY importance DESC
            ''', (email,))
            
            contexts = [
                {
                    'type': row[0],
                    'content': row[1],
                    'importance': row[2],
                    'source': row[3]
                }
                for row in cursor.fetchall()
            ]
            
            conn.close()
            
            return {
                'status': 'success',
                'email': email,
                'profile': profile,
                'contexts': contexts,
                'context_count': len(contexts)
            }
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'email': email
            }

    def generate_personalized_categories(self, profile_data: Optional[Dict] = None) -> List[Dict]:
        """
        Generate personalized email categories based on stored contexts
        
        Args:
            profile_data: Optional specific profile data to focus on
            
        Returns:
            List of generated categories
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Get all contexts or specific profile contexts
            if profile_data and profile_data.get('email'):
                cursor.execute('''
                    SELECT context_type, content, importance 
                    FROM semantic_contexts 
                    WHERE profile_email = ?
                    ORDER BY importance DESC
                ''', (profile_data['email'],))
            else:
                cursor.execute('''
                    SELECT context_type, content, importance 
                    FROM semantic_contexts 
                    ORDER BY importance DESC
                    LIMIT 50
                ''')
            
            contexts = cursor.fetchall()
            conn.close()
            
            if not contexts:
                return self._get_default_categories()
            
            # Generate categories using AI if available
            if self.client:
                return self._ai_generate_categories(contexts)
            else:
                return self._rule_based_categories(contexts)
                
        except Exception as e:
            print(f"Category generation error: {e}")
            return self._get_default_categories()

    def _extract_semantic_contexts(self, profile_data: Dict) -> List[Dict]:
        """Extract semantic contexts from profile data"""
        contexts = []
        
        # Professional context
        if profile_data.get('title'):
            contexts.append({
                'type': 'professional_title',
                'content': profile_data['title'],
                'importance': 0.9,
                'source': 'linkedin_profile'
            })
        
        if profile_data.get('company'):
            contexts.append({
                'type': 'company',
                'content': profile_data['company'],
                'importance': 0.8,
                'source': 'linkedin_profile'
            })
        
        if profile_data.get('industry'):
            contexts.append({
                'type': 'industry',
                'content': profile_data['industry'],
                'importance': 0.7,
                'source': 'linkedin_profile'
            })
        
        # Skills context
        if profile_data.get('skills'):
            for skill in profile_data['skills'][:10]:  # Top 10 skills
                contexts.append({
                    'type': 'skill',
                    'content': skill,
                    'importance': 0.6,
                    'source': 'linkedin_profile'
                })
        
        # Interest context
        if profile_data.get('interests'):
            for interest in profile_data['interests'][:5]:  # Top 5 interests
                contexts.append({
                    'type': 'interest',
                    'content': interest,
                    'importance': 0.5,
                    'source': 'linkedin_profile'
                })
        
        return contexts

    def _ai_generate_categories(self, contexts: List[Tuple]) -> List[Dict]:
        """Use AI to generate personalized categories"""
        try:
            context_text = "\n".join([f"- {ctx[0]}: {ctx[1]} (importance: {ctx[2]})" for ctx in contexts[:20]])
            
            prompt = f"""
            Based on the following professional and personal contexts, generate 8-12 specific email categories that would be most relevant for this person's email management:

            Contexts:
            {context_text}

            Generate categories that are:
            1. Specific to this person's professional and personal interests
            2. Actionable for email organization
            3. Not too generic (avoid "Work", "Personal" - be more specific)
            4. Relevant to their industry and role

            Format as JSON with: category_name, description, keywords (array), priority (1-10)
            """
            
            if not self.client:
                return self._rule_based_categories(contexts)
                
            response = self.client.chat.completions.create(
                model=self.config['model'],
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert at creating personalized email categorization systems. Generate specific, useful categories based on professional and personal context."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=1000,
                temperature=0.7
            )
            
            # Parse AI response
            response_text = response.choices[0].message.content
            if not response_text:
                return self._rule_based_categories(contexts)
            
            response_text = response_text.strip()
            
            # Try to extract JSON from response
            try:
                # Look for JSON array in response
                import re
                json_match = re.search(r'\[.*\]', response_text, re.DOTALL)
                if json_match:
                    categories_data = json.loads(json_match.group())
                else:
                    # Fallback: parse line by line
                    categories_data = self._parse_ai_response(response_text)
                
                # Store generated categories
                self._store_categories(categories_data)
                
                return categories_data
                
            except json.JSONDecodeError:
                print("Failed to parse AI response, using rule-based fallback")
                return self._rule_based_categories(contexts)
                
        except Exception as e:
            print(f"AI category generation error: {e}")
            return self._rule_based_categories(contexts)

    def _rule_based_categories(self, contexts: List[Tuple]) -> List[Dict]:
        """Generate categories using rule-based approach"""
        categories = []
        
        # Analyze contexts to create specific categories
        industries = [ctx[1] for ctx in contexts if ctx[0] == 'industry']
        companies = [ctx[1] for ctx in contexts if ctx[0] == 'company']
        skills = [ctx[1] for ctx in contexts if ctx[0] == 'skill']
        interests = [ctx[1] for ctx in contexts if ctx[0] == 'interest']
        
        # Industry-specific categories
        for industry in industries[:2]:
            categories.append({
                'category_name': f"{industry} Updates",
                'description': f"News and updates related to {industry}",
                'keywords': [industry.lower(), 'news', 'update', 'industry'],
                'priority': 7
            })
        
        # Company-specific categories
        for company in companies[:2]:
            categories.append({
                'category_name': f"{company} Communications",
                'description': f"Communications from or about {company}",
                'keywords': [company.lower(), 'meeting', 'project'],
                'priority': 8
            })
        
        # Skill-based categories
        for skill in skills[:3]:
            categories.append({
                'category_name': f"{skill} Related",
                'description': f"Emails related to {skill}",
                'keywords': [skill.lower(), 'training', 'development'],
                'priority': 6
            })
        
        # Interest-based categories
        for interest in interests[:2]:
            categories.append({
                'category_name': f"{interest} Activities",
                'description': f"Activities and communications about {interest}",
                'keywords': [interest.lower(), 'event', 'activity'],
                'priority': 5
            })
        
        # Add default categories if not enough specific ones
        if len(categories) < 5:
            categories.extend(self._get_default_categories())
        
        return categories[:12]  # Limit to 12 categories

    def _get_default_categories(self) -> List[Dict]:
        """Get default email categories"""
        return [
            {
                'category_name': 'Urgent Communications',
                'description': 'Time-sensitive emails requiring immediate attention',
                'keywords': ['urgent', 'asap', 'deadline', 'emergency'],
                'priority': 10
            },
            {
                'category_name': 'Meeting Requests',
                'description': 'Calendar invites and meeting-related communications',
                'keywords': ['meeting', 'calendar', 'invite', 'appointment'],
                'priority': 8
            },
            {
                'category_name': 'Project Updates',
                'description': 'Status updates and project-related communications',
                'keywords': ['project', 'status', 'update', 'progress'],
                'priority': 7
            },
            {
                'category_name': 'Financial Matters',
                'description': 'Invoices, payments, and financial communications',
                'keywords': ['invoice', 'payment', 'financial', 'bill'],
                'priority': 8
            },
            {
                'category_name': 'Networking',
                'description': 'Professional networking and relationship building',
                'keywords': ['networking', 'connection', 'introduction'],
                'priority': 6
            },
            {
                'category_name': 'Learning & Development',
                'description': 'Training, courses, and skill development',
                'keywords': ['training', 'course', 'learning', 'development'],
                'priority': 5
            }
        ]

    def _store_categories(self, categories: List[Dict]):
        """Store generated categories in database"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            for category in categories:
                cursor.execute('''
                    INSERT OR REPLACE INTO email_categories 
                    (category_name, description, keywords, priority, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                ''', (
                    category['category_name'],
                    category['description'],
                    json.dumps(category.get('keywords', [])),
                    category.get('priority', 5),
                    datetime.now().isoformat()
                ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"Category storage error: {e}")

    def _parse_ai_response(self, response_text: str) -> List[Dict]:
        """Parse AI response that's not in JSON format"""
        categories = []
        lines = response_text.split('\n')
        
        current_category = None
        for line in lines:
            line = line.strip()
            if line.startswith('Category:') or line.startswith('-'):
                if current_category:
                    categories.append(current_category)
                current_category = {
                    'category_name': line.replace('Category:', '').replace('-', '').strip(),
                    'description': '',
                    'keywords': [],
                    'priority': 5
                }
            elif current_category and 'description' in line.lower():
                current_category['description'] = line.split(':', 1)[1].strip() if ':' in line else line
            elif current_category and 'keyword' in line.lower():
                keywords_text = line.split(':', 1)[1].strip() if ':' in line else line
                current_category['keywords'] = [kw.strip() for kw in keywords_text.split(',')]
        
        if current_category:
            categories.append(current_category)
        
        return categories

    def get_status(self) -> Dict:
        """Get current agent status"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) FROM linkedin_profiles')
            profile_count = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM semantic_contexts')
            context_count = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM email_categories')
            category_count = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                'name': self.name,
                'status': self.status,
                'database_stats': {
                    'profiles_stored': profile_count,
                    'contexts_extracted': context_count,
                    'categories_generated': category_count
                },
                'capabilities': [
                    'LinkedIn profile storage',
                    'Semantic context extraction',
                    'Personalized category generation',
                    'Profile context retrieval'
                ],
                'last_activity': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'name': self.name,
                'status': 'error',
                'error': str(e),
                'last_activity': datetime.now().isoformat()
            }

    def test_agent(self) -> Dict:
        """Test agent functionality"""
        test_profile = {
            'email': 'test@example.com',
            'name': 'Test User',
            'title': 'Software Engineer',
            'company': 'Tech Corp',
            'industry': 'Technology',
            'skills': ['Python', 'JavaScript', 'AI'],
            'interests': ['Machine Learning', 'Open Source']
        }
        
        try:
            # Test profile storage
            storage_result = self.store_linkedin_profile(test_profile)
            
            # Test context retrieval
            context_result = self.get_profile_context(test_profile['email'])
            
            # Test category generation
            categories = self.generate_personalized_categories(test_profile)
            
            return {
                'test_status': 'passed',
                'storage_result': storage_result,
                'context_result': context_result,
                'categories_generated': len(categories),
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                'test_status': 'failed',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
