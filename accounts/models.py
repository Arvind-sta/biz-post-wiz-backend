# accounts/models.py

from django.db import models
from django.contrib.auth.models import User
import secrets


class UserToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='auth_tokens')
    token = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'user_tokens'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.token[:20]}..."

    @staticmethod
    def generate_token():
        return secrets.token_urlsafe(32)