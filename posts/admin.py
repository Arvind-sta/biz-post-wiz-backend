# posts/admin.py

from django.contrib import admin
from .models import UserProfile, Post, Goal, Topic,PostImages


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


@admin.register(Goal)
class GoalAdmin(admin.ModelAdmin):
    list_display = ['user', 'goal_text']
    readonly_fields = ['created_at']


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ['topic_text','goal']

@admin.register(PostImages)
class PostImagesAdmin(admin.ModelAdmin):
    list_display = ['image_url']
