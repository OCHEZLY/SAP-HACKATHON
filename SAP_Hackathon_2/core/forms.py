"""
Django Forms for Core Application
"""

from django import forms

class LinkedInUploadForm(forms.Form):
    """Form for uploading LinkedIn PDF profiles"""
    linkedin_pdf = forms.FileField(
        label='LinkedIn Profile PDF',
        help_text='Upload your LinkedIn profile as a PDF file (max 10MB)',
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': '.pdf',
            'id': 'linkedin-pdf-upload'
        })
    )
    
    def clean_linkedin_pdf(self):
        pdf_file = self.cleaned_data.get('linkedin_pdf')
        
        if pdf_file:
            # Check file size (10MB limit)
            if pdf_file.size > 10 * 1024 * 1024:
                raise forms.ValidationError('File size must be less than 10MB')
            
            # Check file extension
            if not pdf_file.name.lower().endswith('.pdf'):
                raise forms.ValidationError('Please upload a PDF file')
        
        return pdf_file
