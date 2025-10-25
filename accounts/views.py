# accounts/views.py

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from .utils import (
    parse_json_body,
    error_response,
    success_response,
    create_token_for_user,
    token_required
)
from posts.models import UserProfile


@csrf_exempt
@require_http_methods(["POST"])
def login_view(request):
    """
    Login endpoint
    Expected JSON: {"username": "user", "password": "pass"}
    Returns: {"success": true, "data": {"token": "...", "user": {...}}}
    """
    data = parse_json_body(request)

    if not data:
        return error_response('Invalid JSON data')

    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return error_response('Username and password are required')

    # Authenticate user
    user = authenticate(username=username, password=password)

    if user is None:
        return error_response('Invalid credentials', status=401)

    if not user.is_active:
        return error_response('Account is disabled', status=403)
    profile, created = UserProfile.objects.get_or_create(user=user, business_name='', business_information='', )

    # Create token
    token = create_token_for_user(user)

    # Prepare response
    user_data = {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'business_name':profile.business_name
    }

    return success_response({
        'token': token,
        'user': user_data
    }, message='Login successful')


@csrf_exempt
@require_http_methods(["POST"])
def register_view(request):
    """
    Register endpoint
    Expected JSON: {"username": "user", "email": "email", "password": "pass"}
    """
    data = parse_json_body(request)

    if not data:
        return error_response('Invalid JSON data')

    username = data.get('username')
    email = data.get('email')
    password = data.get('password')

    if not all([username, email, password]):
        return error_response('Username, email, and password are required')

    # Check if user exists
    if User.objects.filter(username=username).exists():
        return error_response('Username already exists')

    if User.objects.filter(email=email).exists():
        return error_response('Email already exists')

    # Create user
    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
        first_name=data.get('first_name', ''),
        last_name=data.get('last_name', '')
    )

    # Create token
    token = create_token_for_user(user)

    user_data = {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'first_name': user.first_name,
        'last_name': user.last_name,
    }

    return success_response({
        'token': token,
        'user': user_data
    }, message='Registration successful')


@csrf_exempt
@require_http_methods(["POST"])
@token_required
def logout_view(request):
    """
    Logout endpoint - invalidates current token
    Requires: Authorization header with Bearer token
    """
    auth_header = request.headers.get('Authorization', '')
    token = auth_header.replace('Bearer ', '')

    # Deactivate token
    from .models import UserToken
    UserToken.objects.filter(token=token).update(is_active=False)

    return success_response({}, message='Logout successful')


@csrf_exempt
@require_http_methods(["GET"])
@token_required
def profile_view(request):
    """
    Get current user profile
    Requires: Authorization header with Bearer token
    """
    user = request.user

    user_data = {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'date_joined': user.date_joined.isoformat(),
    }

    return success_response(user_data)