from django.db import models
from django.contrib.auth.models import User

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    gmail_authenticated = models.BooleanField(default=False)
    onboarding_completed = models.BooleanField(default=False)
    linkedin_profile_uploaded = models.BooleanField(default=False)
    preferences_set = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile for {self.user.username}"

class LinkedInProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    pdf_file = models.FileField(upload_to='linkedin_profiles/', null=True, blank=True)
    analysis_data = models.JSONField(null=True, blank=True)  # Store analyzed data from linkedin_analyzer
    uploaded_at = models.DateTimeField(auto_now_add=True)
    analyzed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"LinkedIn Profile for {self.user.username}"

class UserPreferences(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    priority_keywords = models.TextField(blank=True, help_text="Comma-separated keywords for priority detection")
    work_domains = models.TextField(blank=True, help_text="Comma-separated work domains/industries")
    important_contacts = models.TextField(blank=True, help_text="Comma-separated important email addresses or domains")
    timezone = models.CharField(max_length=50, default='UTC')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Preferences for {self.user.username}"

    def get_priority_keywords_list(self):
        return [kw.strip() for kw in self.priority_keywords.split(',') if kw.strip()]

    def get_work_domains_list(self):
        return [domain.strip() for domain in self.work_domains.split(',') if domain.strip()]

    def get_important_contacts_list(self):
        return [contact.strip() for contact in self.important_contacts.split(',') if contact.strip()]

class Email(models.Model):
    gmail_id = models.CharField(max_length=255, unique=True)
    subject = models.CharField(max_length=500, blank=True)
    sender = models.EmailField(max_length=255, blank=True)
    date = models.CharField(max_length=255, blank=True)
    body = models.TextField(blank=True)
    is_unread = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Unread Email"
        verbose_name_plural = "Unread Emails"

    def __str__(self):
        return f"{self.subject} - From: {self.sender}"

    def short_body(self):
        return self.body[:100] + "..." if len(self.body) > 100 else self.body
    short_body.short_description = "Body Preview"
    
    def to_dict(self):
        """Convert Email object to dictionary for JSON serialization"""
        return {
            'id': getattr(self, 'id', None),
            'gmail_id': self.gmail_id,
            'subject': self.subject,
            'sender': self.sender,
            'date': self.date,
            'body': self.body,
            'is_unread': self.is_unread,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }