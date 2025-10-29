# posts/views.py
import json
from datetime import datetime
import pytz

from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from accounts.utils import (
    parse_json_body,
    error_response,
    success_response,
    token_required
)

from .image_generation import generate_simple_image, generate_prompt_image
from .models import UserProfile, Post
from .text_generation import generate_social_post


@csrf_exempt
@require_http_methods(["POST"])
@token_required
def create_profile_view(request):
    """
    Create or update user profile
    Expected JSON: {
        "business_name": "My Business",
        "business_information": "We sell...",
        "industry": "Technology",
        "target_audience": "Small businesses"
    }
    """
    data = parse_json_body(request)

    if not data:
        return error_response('Invalid JSON data')

    business_name = data.get('business_name')
    business_information = data.get('business_information')

    if not business_name or not business_information:
        return error_response('Business name and information are required')

    # Create or update profile
    profile, created = UserProfile.objects.update_or_create(
        user=request.user,
        defaults={
            'business_name': business_name,
            'business_information': business_information,
            'industry': data.get('industry', ''),
            'target_audience': data.get('target_audience', ''),
        }
    )

    profile_data = {
        'id': profile.id,
        'business_name': profile.business_name,
        'business_information': profile.business_information,
        'industry': profile.industry,
        'target_audience': profile.target_audience,
        'created_at': profile.created_at.isoformat(),
        'updated_at': profile.updated_at.isoformat(),
    }

    message = 'Profile created successfully' if created else 'Profile updated successfully'
    return success_response(profile_data, message=message)


@csrf_exempt
@require_http_methods(["GET"])
@token_required
def get_profile_view(request):
    """
    Get user profile
    """
    try:
        profile = UserProfile.objects.get(user=request.user)

        profile_data = {
            'id': profile.id,
            'business_name': profile.business_name,
            'business_information': profile.business_information,
            'industry': profile.industry,
            'target_audience': profile.target_audience,
            'created_at': profile.created_at.isoformat(),
            'updated_at': profile.updated_at.isoformat(),
        }

        return success_response(profile_data)

    except UserProfile.DoesNotExist:
        return error_response('Profile not found. Please create a profile first.', status=404)


@csrf_exempt
@require_http_methods(["POST"])
@token_required
def generate_post_view(request):
    """
    Generate a post based on user profile and topic
    Expected JSON: {
        "topic": "Tips for social media marketing"
    }
    """
    data = parse_json_body(request)

    if not data:
        return error_response('Invalid JSON data')

    topic = data.get('topic')

    if not topic:
        return error_response('Topic is required')

    # Get user profile
    try:
        profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        return error_response('Profile not found. Please create a profile first.', status=404)

    # Generate post content (this is where you'd integrate AI/LLM)
    # For now, creating a template-based post
    generated_content, generated_image_url = generate_post_content(
        topic=topic,
        business_name=profile.business_name,
        business_info=profile.business_information,
        industry=profile.industry,
        target_audience=profile.target_audience
    )

    # Save the post
    post = Post.objects.create(
        user=request.user,
        topic=topic,
        generated_content=generated_content,
        business_name=profile.business_name,
        business_info=profile.business_information,
        status='generated',
        base64_image=generated_image_url,

    )

    post_data = {
        'id': post.id,
        'topic': post.topic,
        'generated_content': post.generated_content,
        'business_name': post.business_name,
        'status': post.status,
        'created_at': post.created_at.isoformat(),
        'image_url':generated_image_url
    }

    return success_response(post_data, message='Post generated successfully')


def format_post_data(post):
    # Convert created_at to readable local time
    utc_dt = datetime.fromisoformat(post["created_at"].replace("Z", "+00:00"))
    local_tz = pytz.timezone("Asia/Kolkata")  # your preferred timezone
    local_dt = utc_dt.astimezone(local_tz)
    if post.get('image_url',"")=="url_test":
        post['image_url'] = "https://res.cloudinary.com/dmzm7wpfu/image/upload/v1761378216/Thought-fo.png"

    scheduled_date = local_dt.strftime("%d %b %Y")  # e.g., "25 Oct 2025"
    scheduled_time = local_dt.strftime("%I:%M %p")  # e.g., "03:26 PM"

    platform_posts = []
    for platform, content in post["generated_content"].items():
        temp_post_id = str(post["id"])
        if platform=='instagram':
            temp_post_id = str(post["id"]+1000000)
        if platform=='facebook':
            temp_post_id = str(post["id"]+2000000)
        if platform=='linkedin':
            temp_post_id = str(post["id"]+3000000)

        platform_posts.append({
            "id": temp_post_id,
            "caption": content.get("caption", ""),
            "imageUrl": post.get("image_url", ""),
            "scheduledDate": scheduled_date,
            "scheduledTime": scheduled_time,
            "platform": platform,
            "status": "Generated" if post.get("status") == "generated" else post.get("status")
        })

    return platform_posts

@csrf_exempt
@require_http_methods(["GET"])
@token_required
def list_posts_view(request):
    """
    Get all posts for the authenticated user
    """

    posts = Post.objects.filter(user=request.user)

    posts_data = [{
        'id': post.id,
        'topic': post.topic,
        'generated_content': post.generated_content,
        'business_name': post.business_name,
        'status': post.status,
        'created_at': post.created_at.isoformat(),
        'updated_at': post.updated_at.isoformat(),
        'image_url':post.base64_image
    } for post in posts]
    if request.GET.get('is_generate_content') == 'False':

        formatted = []
        for post in posts_data:
            formatted.extend(format_post_data(post))
        return success_response(formatted)
    return success_response(posts_data)


@csrf_exempt
@require_http_methods(["GET"])
@token_required
def get_post_view(request, post_id):
    """
    Get a specific post by ID
    """
    try:
        post = Post.objects.get(id=post_id, user=request.user)

        post_data = {
            'id': post.id,
            'topic': post.topic,
            'generated_content': post.generated_content,
            'business_name': post.business_name,
            'business_info': post.business_info,
            'status': post.status,
            'created_at': post.created_at.isoformat(),
            'updated_at': post.updated_at.isoformat(),
        }

        return success_response(post_data)

    except Post.DoesNotExist:
        return error_response('Post not found', status=404)


@csrf_exempt
@require_http_methods(["DELETE"])
@token_required
def delete_post_view(request, post_id):
    """
    Delete a specific post
    """
    try:
        post = Post.objects.get(id=post_id, user=request.user)
        post.delete()

        return success_response({}, message='Post deleted successfully')

    except Post.DoesNotExist:
        return error_response('Post not found', status=404)


def generate_post_content(topic, business_name, business_info, industry, target_audience):
    """
    Generate post content based on user profile and topic
    TODO: Integrate with AI/LLM API (OpenAI, Claude, etc.)
    """
    # Template-based generation for now
    content = f"""📢 {business_name, business_info, topic}

About {business_name}:
{business_info}

Industry: {industry or 'Various'}
Target Audience: {target_audience or 'General'}

---

This is a generated post. You can integrate OpenAI, Claude, or any other LLM API here to generate more sophisticated content based on the topic and business information.

To integrate AI:
1. Install: pip install openai
2. Add API key to settings
3. Replace this function with actual AI generation
"""
    content = generate_social_post(business_name, business_info, topic)
    image_prompt = generate_prompt_image(content, topic)
    image_url = generate_simple_image(image_prompt,topic)
    return content, image_url
