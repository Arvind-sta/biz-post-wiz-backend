# posts/admin.py

from django.contrib import admin
from .models import UserProfile, Post

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'business_name', 'industry', 'created_at']
    search_fields = ['user__username', 'business_name', 'industry']
    list_filter = ['industry', 'created_at']

@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ['user', 'topic', 'business_name', 'status', 'created_at']
    search_fields = ['user__username', 'topic', 'business_name']
    list_filter = ['status', 'created_at']
    readonly_fields = ['created_at', 'updated_at']