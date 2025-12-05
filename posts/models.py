# posts/models.py

from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    business_name = models.CharField(max_length=255)
    business_information = models.TextField()
    industry = models.CharField(max_length=100, blank=True, null=True)
    target_audience = models.TextField(blank=True, null=True)
    address = models.TextField(blank=True, null=True)  # address field
    logo_url = models.URLField(blank=True, null=True)  # for logo
    credits = models.IntegerField(default=5)  # ✅ Add this line
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user_profiles'

    def __str__(self):
        return f"{self.user.username} - {self.business_name}"


class Goal(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="goals")
    goal_text = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.goal_text


class Topic(models.Model):
    goal = models.ForeignKey(Goal, on_delete=models.CASCADE, related_name="topics")
    topic_text = models.CharField(max_length=255)

    def __str__(self):
        return self.topic_text


class Post(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('generated', 'Generated'),
        ('published', 'Published'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    topic = models.CharField(max_length=500)
    generated_content = models.JSONField(default={})
    business_name = models.CharField(max_length=255)  # Stored at generation time
    business_info = models.TextField()  # Stored at generation time
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='generated')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    base64_image = models.TextField(default='')
    language = models.CharField(max_length=20, default="english")

    token_text = models.TextField(blank=True, null=True)
    token_image = models.TextField(blank=True, null=True)

    # NEW: Optional references
    goal = models.ForeignKey(Goal, on_delete=models.SET_NULL, null=True, blank=True, related_name='posts')
    topic_ref = models.ForeignKey(Topic, on_delete=models.SET_NULL, null=True, blank=True, related_name='posts')
    is_ten_day = models.BooleanField(blank=True, null=True)

    class Meta:
        db_table = 'posts'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.topic[:50]}"


class PostImages(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="post")
    image_url = models.TextField(max_length=1000, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.image_url
