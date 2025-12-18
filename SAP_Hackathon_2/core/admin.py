from django.contrib import admin
from .models import Email

@admin.register(Email)
class EmailAdmin(admin.ModelAdmin):
    list_display = ['subject', 'sender', 'short_body', 'is_unread', 'created_at']
    list_filter = ['is_unread', 'created_at', 'sender']
    search_fields = ['subject', 'sender', 'body']
    readonly_fields = ['gmail_id', 'created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('Email Info', {
            'fields': ('gmail_id', 'subject', 'sender', 'date')
        }),
        ('Content', {
            'fields': ('body',),
            'classes': ['wide']
        }),
        ('Status', {
            'fields': ('is_unread',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ['collapse']
        })
    )
    
    def has_add_permission(self, request):
        return False  # Prevent manual addition of emails
