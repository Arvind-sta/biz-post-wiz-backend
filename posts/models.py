# posts/models.py

from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    business_name = models.CharField(max_length=255)
    business_information = models.TextField()
    industry = models.CharField(max_length=100, blank=True, null=True)
    target_audience = models.TextField(blank=True, null=True)
    credits = models.IntegerField(default=5)  # ✅ Add this line
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user_profiles'

    def __str__(self):
        return f"{self.user.username} - {self.business_name}"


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



    class Meta:
        db_table = 'posts'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.topic[:50]}"