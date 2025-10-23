# accounts/utils.py

import json
from django.http import JsonResponse
from django.contrib.auth.models import User
from datetime import datetime, timedelta
from .models import UserToken
from functools import wraps


def json_response(data, status=200):
    """Helper function to return JSON responses"""
    return JsonResponse(data, status=status, safe=False)


def error_response(message, status=400):
    """Helper function to return error responses"""
    return json_response({'error': message}, status=status)


def success_response(data, message=None):
    """Helper function to return success responses"""
    response = {'success': True, 'data': data}
    if message:
        response['message'] = message
    return json_response(response)


def parse_json_body(request):
    """Parse JSON request body"""
    try:
        return json.loads(request.body)
    except json.JSONDecodeError:
        return None


def create_token_for_user(user):
    """Create authentication token for user"""
    token = UserToken.generate_token()
    expires_at = datetime.now() + timedelta(days=7)

    UserToken.objects.create(
        user=user,
        token=token,
        expires_at=expires_at
    )

    return token


def get_user_from_token(token):
    """Get user from authentication token"""
    try:
        user_token = UserToken.objects.select_related('user').get(
            token=token,
            is_active=True,
            expires_at__gt=datetime.now()
        )
        return user_token.user
    except UserToken.DoesNotExist:
        return None


def token_required(view_func):
    """Decorator to require authentication token"""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        auth_header = request.headers.get('Authorization', '')

        if not auth_header.startswith('Bearer '):
            return error_response('Authentication required', status=401)

        token = auth_header.replace('Bearer ', '')
        user = get_user_from_token(token)

        if not user:
            return error_response('Invalid or expired token', status=401)

        request.user = user
        return view_func(request, *args, **kwargs)

    return wrapper