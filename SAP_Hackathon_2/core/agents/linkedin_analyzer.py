"""
LinkedIn Profile PDF Analyzer
Extracts and analyzes LinkedIn profile data from PDF uploads
"""

import os
import json
import re
from datetime import datetime
from typing import Dict, List, Optional
import PyPDF2
from django.conf import settings
import openai

class LinkedInProfileAnalyzer:
    def __init__(self):
        self.name = "LinkedIn Profile Analyzer"
        self.status = "active"
        self.config = self._load_config()
        
        # Initialize OpenAI client
        if self.config.get('openai_api_key'):
            self.client = openai.OpenAI(api_key=self.config['openai_api_key'])
        else:
            self.client = None
            print("⚠️ OpenAI API key not found. LinkedIn analysis may be limited.")

    def _load_config(self) -> Dict:
        """Load configuration for the analyzer"""
        try:
            config_path = os.path.join(settings.BASE_DIR, 'core', 'agents', 'config.json')
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Config load error: {e}")
        
        return {
            'openai_api_key': os.getenv('OPENAI_API_KEY', ''),
            'model': 'gpt-3.5-turbo',
            'max_tokens': 4096,
            'temperature': 0.3
        }

    def process_linkedin_pdf(self, pdf_file_path: str) -> Dict:
        """Main method to process LinkedIn PDF file"""
        try:
            # Open and analyze the PDF file
            with open(pdf_file_path, 'rb') as pdf_file:
                return self.analyze_linkedin_profile(pdf_file)
        except Exception as e:
            return {
                'status': 'error',
                'error': f'Failed to process PDF file: {str(e)}',
                'timestamp': datetime.now().isoformat()
            }

    def extract_pdf_text(self, pdf_file) -> str:
        """Extract text content from PDF file"""
        try:
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            text_content = ""
            
            for page in pdf_reader.pages:
                text_content += page.extract_text() + "\n"
            
            return text_content.strip()
        except Exception as e:
            print(f"PDF extraction error: {e}")
            return ""

    def analyze_linkedin_profile(self, pdf_file) -> Dict:
        """Analyze LinkedIn profile from PDF and create personalization profile"""
        try:
            # Extract text from PDF
            profile_text = self.extract_pdf_text(pdf_file)
            
            if not profile_text:
                return {
                    'status': 'error',
                    'error': 'Could not extract text from PDF',
                    'timestamp': datetime.now().isoformat()
                }

            # Use AI to analyze the profile if available
            if self.client:
                profile_analysis = self._ai_analyze_profile(profile_text)
            else:
                profile_analysis = self._rule_based_profile_analysis(profile_text)

            # Create personalization rules
            personalization_rules = self._create_personalization_rules(profile_analysis)
            
            # Generate skill gap analysis and learning recommendations
            learning_analysis = self._generate_learning_recommendations(profile_analysis, profile_text)

            result = {
                'status': 'success',
                'analysis_timestamp': datetime.now().isoformat(),
                'profile_analysis': profile_analysis,
                'personalization_rules': personalization_rules,
                'learning_analysis': learning_analysis,
                'raw_text_preview': profile_text[:500] + "..." if len(profile_text) > 500 else profile_text
            }

            # Save the profile for future use
            self._save_profile_analysis(result)
            
            return result

        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def _ai_analyze_profile(self, profile_text: str) -> Dict:
        """Use AI to analyze LinkedIn profile content"""
        try:
            prompt = f"""
            Analyze the following LinkedIn profile and extract key professional information for email personalization.
            
            LinkedIn Profile Content:
            {profile_text[:3000]}  # Limit to avoid token limits
            
            Extract and return a JSON response with:
            - current_role: Current job title and company
            - industry: Primary industry/sector
            - seniority_level: "Executive", "Senior", "Mid-level", "Junior", "Student"
            - key_skills: List of main professional skills
            - interests: Professional interests and focus areas
            - companies: List of current and previous companies
            - education: Educational background
            - priority_keywords: Keywords that would indicate high priority for this person
            - networking_style: "Formal", "Casual", "Technical", "Business-focused"
            - response_patterns: Likely email response preferences
            - stakeholder_importance: Types of people/companies that would be high priority
            - business_focus: Main business areas of interest
            - communication_preferences: Preferred communication style indicators
            """
            
            if not self.client:
                return {}
                
            response = self.client.chat.completions.create(
                model=self.config.get('model', 'gpt-3.5-turbo'),
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1000,
                temperature=0.3
            )
            
            content = response.choices[0].message.content
            if not content:
                return {}
            return json.loads(content)
            
        except Exception as e:
            print(f"AI profile analysis failed: {e}")
            return self._rule_based_profile_analysis(profile_text)

    def _rule_based_profile_analysis(self, profile_text: str) -> Dict:
        """Fallback rule-based profile analysis"""
        text_lower = profile_text.lower()
        
        # Extract basic information using patterns
        analysis = {
            'current_role': self._extract_current_role(text_lower),
            'industry': self._extract_industry(text_lower),
            'seniority_level': self._determine_seniority(text_lower),
            'key_skills': self._extract_skills(text_lower),
            'interests': self._extract_interests(text_lower),
            'companies': self._extract_companies(text_lower),
            'education': self._extract_education(text_lower),
            'priority_keywords': self._generate_priority_keywords(text_lower),
            'networking_style': self._determine_networking_style(text_lower),
            'response_patterns': self._determine_response_patterns(text_lower),
            'stakeholder_importance': self._determine_stakeholder_importance(text_lower),
            'business_focus': self._extract_business_focus(text_lower),
            'communication_preferences': self._determine_communication_preferences(text_lower)
        }
        
        return analysis

    def _extract_current_role(self, text: str) -> str:
        """Extract current job title and company"""
        # Look for common patterns
        patterns = [
            r'current(?:ly)?\s+(?:working\s+)?(?:as\s+)?([^.\n]+)',
            r'(?:ceo|cto|cfo|director|manager|lead|senior|junior)\s+(?:at\s+)?([^.\n]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()[:100]
        
        return "Not specified"

    def _extract_industry(self, text: str) -> str:
        """Extract industry/sector"""
        industries = {
            'technology': ['software', 'tech', 'ai', 'machine learning', 'data science', 'programming'],
            'finance': ['finance', 'banking', 'investment', 'accounting', 'financial'],
            'healthcare': ['healthcare', 'medical', 'hospital', 'pharmaceutical', 'health'],
            'education': ['education', 'university', 'teaching', 'academic', 'research'],
            'marketing': ['marketing', 'advertising', 'brand', 'digital marketing'],
            'consulting': ['consulting', 'consultant', 'advisory', 'strategy'],
            'sales': ['sales', 'business development', 'account management'],
            'operations': ['operations', 'supply chain', 'logistics', 'project management']
        }
        
        for industry, keywords in industries.items():
            if any(keyword in text for keyword in keywords):
                return industry.title()
        
        return "General Business"

    def _determine_seniority(self, text: str) -> str:
        """Determine seniority level"""
        executive_keywords = ['ceo', 'cto', 'cfo', 'president', 'vp', 'vice president', 'director', 'head of']
        senior_keywords = ['senior', 'lead', 'principal', 'architect', 'manager']
        junior_keywords = ['junior', 'associate', 'assistant', 'intern', 'entry level']
        
        if any(keyword in text for keyword in executive_keywords):
            return "Executive"
        elif any(keyword in text for keyword in senior_keywords):
            return "Senior"
        elif any(keyword in text for keyword in junior_keywords):
            return "Junior"
        else:
            return "Mid-level"

    def _extract_skills(self, text: str) -> List[str]:
        """Extract professional skills"""
        skill_patterns = [
            r'skills?[:\s]+([^.\n]+)',
            r'experienced?\s+in\s+([^.\n]+)',
            r'expertise\s+in\s+([^.\n]+)'
        ]
        
        skills = set()
        for pattern in skill_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                # Split by common delimiters
                skill_list = re.split(r'[,;|•\n]', match)
                for skill in skill_list:
                    skill = skill.strip()
                    if len(skill) > 2 and len(skill) < 50:
                        skills.add(skill)
        
        return list(skills)[:10]  # Limit to top 10

    def _extract_interests(self, text: str) -> List[str]:
        """Extract professional interests"""
        interest_keywords = [
            'interested in', 'passionate about', 'focused on', 'specializing in',
            'expertise in', 'working on', 'building', 'developing'
        ]
        
        interests = set()
        for keyword in interest_keywords:
            pattern = rf'{keyword}\s+([^.\n]+)'
            matches = re.findall(pattern, text)
            for match in matches:
                interests.add(match.strip()[:100])
        
        return list(interests)[:5]

    def _extract_companies(self, text: str) -> List[str]:
        """Extract company names"""
        # Simple pattern matching for company names
        company_patterns = [
            r'(?:at|@)\s+([A-Z][a-zA-Z\s&]+(?:Inc|LLC|Corp|Ltd|Company)?)',
            r'([A-Z][a-zA-Z\s&]+(?:Inc|LLC|Corp|Ltd|Company))'
        ]
        
        companies = set()
        for pattern in company_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if len(match) > 2 and len(match) < 50:
                    companies.add(match.strip())
        
        return list(companies)[:5]

    def _extract_education(self, text: str) -> List[str]:
        """Extract education information"""
        education_keywords = ['university', 'college', 'degree', 'mba', 'bachelor', 'master', 'phd']
        education = []
        
        for keyword in education_keywords:
            pattern = rf'{keyword}[^.\n]*'
            matches = re.findall(pattern, text, re.IGNORECASE)
            education.extend(matches[:2])
        
        return education[:3]

    def _generate_priority_keywords(self, text: str) -> List[str]:
        """Generate keywords that would indicate priority based on profile"""
        seniority = self._determine_seniority(text)
        industry = self._extract_industry(text).lower()
        
        priority_keywords = ['urgent', 'important', 'deadline']
        
        # Add seniority-based keywords
        if seniority == "Executive":
            priority_keywords.extend(['board meeting', 'strategic', 'executive decision'])
        elif seniority == "Senior":
            priority_keywords.extend(['team meeting', 'project milestone', 'client review'])
        
        # Add industry-specific keywords
        industry_keywords = {
            'technology': ['deployment', 'bug', 'system down', 'release'],
            'finance': ['financial', 'budget', 'audit', 'compliance'],
            'healthcare': ['patient', 'medical', 'clinical'],
            'sales': ['deal', 'proposal', 'client', 'contract']
        }
        
        if industry in industry_keywords:
            priority_keywords.extend(industry_keywords[industry])
        
        return priority_keywords

    def _determine_networking_style(self, text: str) -> str:
        """Determine networking/communication style"""
        if any(word in text for word in ['formal', 'professional', 'corporate']):
            return "Formal"
        elif any(word in text for word in ['technical', 'engineering', 'developer']):
            return "Technical"
        elif any(word in text for word in ['casual', 'friendly', 'collaborative']):
            return "Casual"
        else:
            return "Business-focused"

    def _determine_response_patterns(self, text: str) -> Dict:
        """Determine likely response patterns"""
        seniority = self._determine_seniority(text)
        
        patterns = {
            "Executive": {
                "response_time": "Quick for strategic items, delegates others",
                "preferred_length": "Brief summaries preferred",
                "decision_making": "High-level strategic focus"
            },
            "Senior": {
                "response_time": "Same day for important items",
                "preferred_length": "Detailed but concise",
                "decision_making": "Tactical and operational focus"
            },
            "Mid-level": {
                "response_time": "Within 1-2 days",
                "preferred_length": "Comprehensive information",
                "decision_making": "Collaborative approach"
            },
            "Junior": {
                "response_time": "Prompt responses",
                "preferred_length": "Detailed explanations helpful",
                "decision_making": "Seeks guidance"
            }
        }
        
        return patterns.get(seniority, patterns["Mid-level"])

    def _determine_stakeholder_importance(self, text: str) -> List[str]:
        """Determine what types of stakeholders would be high priority"""
        seniority = self._determine_seniority(text)
        industry = self._extract_industry(text).lower()
        
        stakeholders = ['clients', 'customers']
        
        if seniority == "Executive":
            stakeholders.extend(['board members', 'investors', 'strategic partners'])
        elif seniority == "Senior":
            stakeholders.extend(['team leads', 'department heads', 'key clients'])
        
        if industry == 'technology':
            stakeholders.extend(['developers', 'product managers', 'tech leads'])
        elif industry == 'sales':
            stakeholders.extend(['prospects', 'sales team', 'account managers'])
        
        return stakeholders

    def _extract_business_focus(self, text: str) -> List[str]:
        """Extract main business focus areas"""
        focus_keywords = [
            'strategy', 'growth', 'innovation', 'digital transformation',
            'customer experience', 'operational efficiency', 'market expansion',
            'product development', 'team building', 'revenue growth'
        ]
        
        focus_areas = []
        for keyword in focus_keywords:
            if keyword in text:
                focus_areas.append(keyword.title())
        
        return focus_areas[:5]

    def _determine_communication_preferences(self, text: str) -> Dict:
        """Determine communication preferences"""
        networking_style = self._determine_networking_style(text)
        seniority = self._determine_seniority(text)
        
        preferences = {
            "tone": "Professional" if networking_style == "Formal" else "Collaborative",
            "detail_level": "High-level" if seniority == "Executive" else "Detailed",
            "response_expectation": "Quick acknowledgment" if seniority == "Executive" else "Thoughtful response",
            "meeting_preference": "Brief strategic discussions" if seniority == "Executive" else "Detailed planning sessions"
        }
        
        return preferences

    def _create_personalization_rules(self, profile_analysis: Dict) -> Dict:
        """Create personalization rules based on profile analysis"""
        rules = {
            'priority_adjustments': {
                'keywords': profile_analysis.get('priority_keywords', []),
                'stakeholder_boost': profile_analysis.get('stakeholder_importance', []),
                'industry_focus': profile_analysis.get('business_focus', [])
            },
            'category_preferences': {
                'industry': profile_analysis.get('industry', 'General'),
                'seniority_level': profile_analysis.get('seniority_level', 'Mid-level'),
                'key_skills': profile_analysis.get('key_skills', [])
            },
            'communication_style': profile_analysis.get('communication_preferences', {}),
            'response_patterns': profile_analysis.get('response_patterns', {}),
            'created_at': datetime.now().isoformat()
        }
        
        return rules

    def _save_profile_analysis(self, analysis: Dict):
        """Save profile analysis for future use"""
        try:
            profile_dir = os.path.join(settings.BASE_DIR, 'data', 'profiles')
            os.makedirs(profile_dir, exist_ok=True)
            
            profile_file = os.path.join(profile_dir, 'linkedin_profile.json')
            with open(profile_file, 'w') as f:
                json.dump(analysis, f, indent=2)
                
        except Exception as e:
            print(f"Error saving profile: {e}")

    def get_personalization_rules(self) -> Dict:
        """Get saved personalization rules"""
        try:
            profile_file = os.path.join(settings.BASE_DIR, 'data', 'profiles', 'linkedin_profile.json')
            if os.path.exists(profile_file):
                with open(profile_file, 'r') as f:
                    analysis = json.load(f)
                    return analysis.get('personalization_rules', {})
        except Exception as e:
            print(f"Error loading profile: {e}")
        
        return {}

    def apply_personalization(self, email_data: Dict, base_priority: Dict) -> Dict:
        """Apply personalization rules to email priority/categorization"""
        rules = self.get_personalization_rules()
        if not rules:
            return base_priority
        
        # Get personalization rules
        priority_adjustments = rules.get('priority_adjustments', {})
        personal_keywords = priority_adjustments.get('keywords', [])
        important_stakeholders = priority_adjustments.get('stakeholder_boost', [])
        
        # Create enhanced priority analysis
        enhanced_priority = base_priority.copy()
        original_score = enhanced_priority.get('priority_score', 1)
        original_weight = enhanced_priority.get('sort_weight', 10)
        
        # Apply personalization boosts
        personalization_boost = 0
        boost_reasons = []
        
        email_content = f"{email_data.get('subject', '')} {email_data.get('body', '')}".lower()
        sender = email_data.get('sender', '').lower()
        
        # Check for personal priority keywords
        for keyword in personal_keywords:
            if keyword.lower() in email_content:
                personalization_boost += 1
                boost_reasons.append(f"Personal priority keyword: {keyword}")
        
        # Check for important stakeholder types
        for stakeholder in important_stakeholders:
            if stakeholder.lower() in email_content or stakeholder.lower() in sender:
                personalization_boost += 1.5
                boost_reasons.append(f"Important stakeholder: {stakeholder}")
        
        # Apply boost to scores
        if personalization_boost > 0:
            enhanced_priority['priority_score'] = min(10, original_score + personalization_boost)
            enhanced_priority['sort_weight'] = min(100, original_weight + (personalization_boost * 10))
            enhanced_priority['personalization_applied'] = True
            enhanced_priority['personalization_boost'] = personalization_boost
            enhanced_priority['boost_reasons'] = boost_reasons
            
            # Update priority level if significantly boosted
            new_score = enhanced_priority['priority_score']
            if new_score >= 8:
                enhanced_priority['priority_level'] = 'critical'
            elif new_score >= 6:
                enhanced_priority['priority_level'] = 'high'
            elif new_score >= 4:
                enhanced_priority['priority_level'] = 'medium'
        
        return enhanced_priority

    def get_profile_analysis(self) -> Dict:
        """Get saved profile analysis"""
        try:
            profile_file = os.path.join(settings.BASE_DIR, 'data', 'profiles', 'linkedin_profile.json')
            if os.path.exists(profile_file):
                with open(profile_file, 'r') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Error loading profile analysis: {e}")
        
        return {}

    def _generate_learning_recommendations(self, profile_analysis: Dict, profile_text: str) -> Dict:
        """Generate skill gap analysis and personalized learning recommendations"""
        try:
            if not self.client:
                return self._rule_based_learning_recommendations(profile_analysis)
            
            current_role = profile_analysis.get('current_role', 'Professional')
            industry = profile_analysis.get('industry', 'General Business')
            seniority_level = profile_analysis.get('seniority_level', 'Mid-level')
            current_skills = profile_analysis.get('key_skills', [])
            
            prompt = f"""
            Based on this professional profile, provide a comprehensive skill gap analysis and learning recommendations.
            
            Current Profile:
            - Role: {current_role}
            - Industry: {industry}
            - Seniority: {seniority_level}
            - Current Skills: {', '.join(current_skills[:10])}
            
            Profile Context: {profile_text[:1500]}
            
            Provide a JSON response with:
            {{
                "skill_gaps": [
                    {{
                        "skill": "Skill name",
                        "importance": "Critical|High|Medium|Low",
                        "current_level": "None|Beginner|Intermediate|Advanced",
                        "target_level": "Beginner|Intermediate|Advanced|Expert",
                        "reason": "Why this skill is important for their role/industry",
                        "impact": "How this skill will benefit their career"
                    }}
                ],
                "learning_priorities": [
                    {{
                        "category": "Technical|Leadership|Industry|Communication",
                        "skills": ["skill1", "skill2"],
                        "timeline": "1-3 months|3-6 months|6-12 months",
                        "rationale": "Why focus on these skills first"
                    }}
                ],
                "microlearning_tips": [
                    {{
                        "skill": "Skill name",
                        "daily_tips": ["15-minute daily action", "5-minute practice"],
                        "weekly_goals": ["Weekly milestone or project"],
                        "resources": ["Specific platform, course, or tool"],
                        "practice_methods": ["How to practice this skill"]
                    }}
                ],
                "learning_checklist": [
                    {{
                        "category": "Category name",
                        "items": [
                            {{
                                "task": "Specific learning task",
                                "estimated_time": "Time to complete",
                                "difficulty": "Beginner|Intermediate|Advanced",
                                "prerequisite": "What's needed before this",
                                "outcome": "What they'll achieve"
                            }}
                        ]
                    }}
                ],
                "career_progression": {{
                    "next_role_suggestions": ["Potential next career steps"],
                    "key_skills_for_advancement": ["Critical skills for promotion"],
                    "industry_trends": ["Relevant industry trends to follow"],
                    "networking_focus": ["Types of professionals to connect with"]
                }}
            }}
            
            Focus on practical, actionable recommendations that are specific to their industry and career level.
            """
            
            response = self.client.chat.completions.create(
                model=self.config.get('model', 'gpt-4'),
                messages=[{"role": "user", "content": prompt}],
                max_tokens=2000,
                temperature=0.3
            )
            
            content = response.choices[0].message.content
            if not content:
                return self._rule_based_learning_recommendations(profile_analysis)
            
            learning_analysis = json.loads(content)
            learning_analysis['generated_by'] = 'ai_analysis'
            learning_analysis['analysis_date'] = datetime.now().isoformat()
            
            return learning_analysis
            
        except Exception as e:
            print(f"AI learning analysis failed: {e}")
            return self._rule_based_learning_recommendations(profile_analysis)

    def _rule_based_learning_recommendations(self, profile_analysis: Dict) -> Dict:
        """Fallback rule-based learning recommendations"""
        industry = profile_analysis.get('industry', 'General Business').lower()
        seniority = profile_analysis.get('seniority_level', 'Mid-level')
        current_skills = profile_analysis.get('key_skills', [])
        
        # Industry-specific skill recommendations
        industry_skills = {
            'technology': {
                'critical': ['Cloud Computing', 'AI/Machine Learning', 'Cybersecurity', 'Data Analytics'],
                'high': ['DevOps', 'API Development', 'Mobile Development', 'System Architecture'],
                'medium': ['UI/UX Design', 'Database Management', 'Agile Methodologies']
            },
            'finance': {
                'critical': ['Financial Modeling', 'Risk Management', 'Regulatory Compliance', 'Data Analysis'],
                'high': ['Digital Banking', 'Fintech Solutions', 'Investment Analysis', 'Financial Reporting'],
                'medium': ['Excel Advanced', 'Presentation Skills', 'Client Management']
            },
            'healthcare': {
                'critical': ['Healthcare Technology', 'Patient Care Systems', 'Medical Regulations', 'Data Privacy'],
                'high': ['Telemedicine', 'Electronic Health Records', 'Quality Improvement', 'Medical Research'],
                'medium': ['Patient Communication', 'Healthcare Analytics', 'Medical Writing']
            },
            'marketing': {
                'critical': ['Digital Marketing', 'Data Analytics', 'Social Media Strategy', 'Content Marketing'],
                'high': ['SEO/SEM', 'Marketing Automation', 'Customer Journey Mapping', 'A/B Testing'],
                'medium': ['Graphic Design', 'Video Marketing', 'Email Marketing']
            }
        }
        
        # Seniority-specific skills
        seniority_skills = {
            'Executive': ['Strategic Planning', 'Leadership', 'Board Reporting', 'Change Management'],
            'Senior': ['Team Leadership', 'Project Management', 'Mentoring', 'Strategic Thinking'],
            'Mid-level': ['Technical Expertise', 'Communication', 'Problem Solving', 'Process Improvement'],
            'Junior': ['Foundation Skills', 'Learning Agility', 'Collaboration', 'Time Management']
        }
        
        # Get relevant skills for this profile
        relevant_skills = industry_skills.get(industry, industry_skills['technology'])
        seniority_focus = seniority_skills.get(seniority, seniority_skills['Mid-level'])
        
        # Create skill gaps (skills not in current profile)
        current_skills_lower = [skill.lower() for skill in current_skills]
        skill_gaps = []
        
        for importance, skills in relevant_skills.items():
            for skill in skills:
                if not any(skill.lower() in current_skill for current_skill in current_skills_lower):
                    skill_gaps.append({
                        'skill': skill,
                        'importance': importance.title(),
                        'current_level': 'None',
                        'target_level': 'Intermediate' if importance == 'critical' else 'Beginner',
                        'reason': f'Essential for {industry} professionals',
                        'impact': f'Will enhance career prospects in {industry}'
                    })
        
        # Create microlearning tips
        microlearning_tips = []
        for gap in skill_gaps[:5]:  # Top 5 skills
            skill = gap['skill']
            microlearning_tips.append({
                'skill': skill,
                'daily_tips': [
                    f"Read 1 article about {skill} (10 min)",
                    f"Watch a short tutorial on {skill} (15 min)"
                ],
                'weekly_goals': [f"Complete a small project using {skill}"],
                'resources': ["LinkedIn Learning", "Coursera", "YouTube"],
                'practice_methods': [f"Apply {skill} in current work projects"]
            })
        
        # Create learning checklist
        learning_checklist = [
            {
                'category': 'Foundation Skills',
                'items': [
                    {
                        'task': f"Learn basics of {skill_gaps[0]['skill'] if skill_gaps else 'Communication'}",
                        'estimated_time': '2-4 weeks',
                        'difficulty': 'Beginner',
                        'prerequisite': 'None',
                        'outcome': 'Basic understanding and practical knowledge'
                    }
                ]
            }
        ]
        
        return {
            'skill_gaps': skill_gaps[:8],  # Top 8 skill gaps
            'learning_priorities': [
                {
                    'category': 'Technical',
                    'skills': [gap['skill'] for gap in skill_gaps[:3] if gap['importance'] == 'Critical'],
                    'timeline': '3-6 months',
                    'rationale': 'Critical skills for career advancement'
                }
            ],
            'microlearning_tips': microlearning_tips,
            'learning_checklist': learning_checklist,
            'career_progression': {
                'next_role_suggestions': [f"Senior {profile_analysis.get('current_role', 'Professional')}"],
                'key_skills_for_advancement': seniority_focus,
                'industry_trends': [f"{industry.title()} Digital Transformation"],
                'networking_focus': [f"{industry.title()} professionals", "Industry leaders"]
            },
            'generated_by': 'rule_based_analysis',
            'analysis_date': datetime.now().isoformat()
        }

    def get_status(self) -> Dict:
        """Get agent status"""
        return {
            'name': 'LinkedIn Profile Analyzer',
            'status': 'active',
            'capabilities': [
                'PDF text extraction',
                'AI profile analysis',
                'Personalization rules generation',
                'Email priority enhancement',
                'Professional background analysis',
                'Skill gap analysis',
                'Learning recommendations',
                'Career progression guidance'
            ],
            'last_activity': datetime.now().isoformat()
        }
