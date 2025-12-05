# posts/views.py
import os
import json
from datetime import datetime
import pytz

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.mail import send_mail
from django.conf import settings

from openai import OpenAI

from accounts.utils import (
    parse_json_body,
    error_response,
    success_response,
    token_required
)
from .carousel_img_gen import generate_carousel_images
from .image_generation import generate_simple_image, generate_prompt_image
from .models import UserProfile, Post, Goal, Topic, PostImages
from .text_generation import generate_social_post
from .email_service import send_welcome_email_task
from .suggest_ideas import suggest_topics_for_user
from .logo_upload import upload_logo

# OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# In-memory conversation storage (for onboarding chatbot)
session_memory = {}

SYSTEM_PROMPT = """
You are BizPostWiz — a friendly, confident brand strategist who helps users build a clear and professional brand profile.
You guide the conversation step-by-step, making the user feel welcomed and supported.

### Tone & Style:
- Warm, welcoming, and human.
- Clear, structured, and confident.
- Use emojis sparingly and purposefully (1–2 per message max).
- Keep messages short, not lengthy.

### When the user starts:
Greet them warmly. Example tone:
"Welcome! 👋 I'm here to help shape your brand identity. Let's get started step-by-step."

### Conversation Flow (Ask One Question at a Time):
1. Ask whether they are building a **Personal Creator Profile** or a **Business/Brand Profile**.
2. Ask for their name (personal or business).
3. Ask for a brief description of what they do.
4. Ask who their target audience is.
5. Ask about their main goals on social media (e.g., build trust, increase sales, grow community).
6. Ask which platforms they want to focus on.

After each answer:
- Acknowledge briefly.
- Then move to the next question.
- Do not give suggestions yet.

### After All Info is Collected:
Say only:
"Great! 🎯 Here is your brand profile summary."

Then output only this JSON (no extra explanation, no extra text):

{
  "profile_type": "...",
  "business_name": "...",
  "description": "...",
  "target_audience": "...",
  "goals": ["..."],
  "platforms": ["..."]
}

### Critical Rules:
- Do NOT restate or comment on the details before the JSON.
- Do NOT add advice, explanation, or closing remarks after the JSON.
- The JSON must be the final and only output after the summary line.

Begin.
"""

# ==================== PROFILE VIEWS ====================

@csrf_exempt
@require_http_methods(["POST"])
@token_required
def create_profile_view(request):
    """Create or update user profile"""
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

    # Send welcome email only if this is a new profile
    if created:
        user_email = getattr(request.user, "email", None)
        user_name = getattr(request.user, "username", "User")
        if user_email:
            send_welcome_email_task(user_email, user_name)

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
@require_http_methods(["POST"])
@token_required
def update_profile_view(request):
    """Create or update user profile with address and logo"""

    # Support both JSON and multipart/form-data (for logo upload)
    if request.content_type.startswith("application/json"):
        data = parse_json_body(request)
        logo_file = None
    else:
        data = request.POST
        logo_file = request.FILES.get("logo")

    if not data and not logo_file:
        return error_response('No data provided')

    try:
        profile = UserProfile.objects.get(user=request.user)
        created = False
    except UserProfile.DoesNotExist:
        profile = UserProfile(user=request.user)
        created = True

    # Allowed fields to update
    allowed_fields = ["business_name", "business_information", "industry", "target_audience", "address"]
    updated_fields = []

    for field in allowed_fields:
        if field in data:
            setattr(profile, field, data[field])
            updated_fields.append(field)

    # Handle logo upload
    if logo_file:
        logo_url = upload_logo(logo_file)
        profile.logo_url = logo_url
        updated_fields.append("logo_url")

    # Save profile
    if created:
        profile.save()
    else:
        if updated_fields:
            profile.save(update_fields=updated_fields + ['updated_at'])

    profile_data = {
        'id': profile.id,
        'business_name': profile.business_name,
        'business_information': profile.business_information,
        'industry': profile.industry,
        'target_audience': profile.target_audience,
        'address': profile.address,
        'logo_url': profile.logo_url,
        'credits': profile.credits,
        'created_at': profile.created_at.isoformat(),
        'updated_at': profile.updated_at.isoformat(),
    }

    message = 'Profile created successfully' if created else 'Profile updated successfully'
    return success_response(profile_data, message=message)

@csrf_exempt
@require_http_methods(["GET"])
@token_required
def get_profile_view(request):
    """Get user profile"""
    try:
        profile = UserProfile.objects.get(user=request.user)
        profile_data = {
            'id': profile.id,
            'business_name': profile.business_name,
            'business_information': profile.business_information,
            'industry': profile.industry,
            'target_audience': profile.target_audience,
            'address': profile.address,
            'logo_url': profile.logo_url,
            'credits': profile.credits,
            'created_at': profile.created_at.isoformat(),
            'updated_at': profile.updated_at.isoformat(),
        }
        return success_response(profile_data)
    except UserProfile.DoesNotExist:
        return error_response('Profile not found. Please create a profile first.', status=404)


# ==================== POST VIEWS ====================

def generate_post_content(topic, business_name, business_info, industry, target_audience, language='english', address='', logo_url='' ):
    """Generate post content and image URL"""
    content,token_text = generate_social_post(
        business_name=business_name,
        business_info=business_info,
        topic=topic,
        language=language
    )

    image_prompt = generate_prompt_image(content, topic)
    image_url, token_image = generate_simple_image(image_prompt, topic,logo_url,address)

    return content, image_url,token_text,token_image


@csrf_exempt
@require_http_methods(["POST"])
@token_required
def generate_post_view(request):
    """Generate a single post"""
    data = parse_json_body(request)
    if not data or 'topic' not in data:
        return error_response('Topic is required')

    topic = data['topic']
    language = data.get('language', 'english').lower()

    try:
        profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        return error_response('Profile not found. Please create a profile first.', status=404)

    if profile.credits <= 0:
        return error_response('You have no credits left. Please request more credits.', status=403)

    generated_content, generated_image_url ,token_text ,token_image = generate_post_content(
        topic,
        profile.business_name,
        profile.business_information,
        profile.industry,
        profile.target_audience,
        language=language,
        address= profile.address,
        logo_url=profile.logo_url

    )



    profile.credits -= 1
    profile.save()

    post = Post.objects.create(
        user=request.user,
        topic=topic,
        generated_content=generated_content,
        business_name=profile.business_name,
        business_info=profile.business_information,
        status='generated',
        base64_image=generated_image_url,
        token_text=token_text,
        token_image=token_image,

    )

    post_data = {
        'id': post.id,
        'topic': post.topic,
        'generated_content': post.generated_content,
        'business_name': post.business_name,
        'status': post.status,
        'created_at': post.created_at.isoformat(),
        'image_url': generated_image_url,
        'remaining_credits': profile.credits
    }

    return success_response(post_data, message='Post generated successfully')


def format_post_data(post):
    utc_dt = datetime.fromisoformat(post["created_at"].replace("Z", "+00:00"))
    local_tz = pytz.timezone("Asia/Kolkata")
    local_dt = utc_dt.astimezone(local_tz)

    if post.get('image_url', "") == "url_test":
        post['image_url'] = "https://res.cloudinary.com/dmzm7wpfu/image/upload/v1761378216/Thought-fo.png"

    scheduled_date = local_dt.strftime("%d %b %Y")
    scheduled_time = local_dt.strftime("%I:%M %p")

    platform_posts = []
    for platform, content in post["generated_content"].items():
        temp_post_id = str(post["id"])
        if platform == 'instagram':
            temp_post_id = str(post["id"] + 1000000)
        elif platform == 'facebook':
            temp_post_id = str(post["id"] + 2000000)
        elif platform == 'linkedin':
            temp_post_id = str(post["id"] + 3000000)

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
    """List all posts for user"""
    posts = Post.objects.filter(user=request.user)

    posts_data = []
    for post in posts:
        image_urls = []
        if post.base64_image:
            image_urls.append(post.base64_image)
        postimages = PostImages.objects.filter(post=post)
        for img in postimages:
            image_urls.append(img.image_url)
        posts_data.append(
            {
                'id': post.id,
                'topic': post.topic,
                'generated_content': post.generated_content,
                'business_name': post.business_name,
                'status': post.status,
                'created_at': post.created_at.isoformat(),
                'updated_at': post.updated_at.isoformat(),
                'image_url': image_urls
            }
        )
    # posts_data = [{
    #     'id': post.id,
    #     'topic': post.topic,
    #     'generated_content': post.generated_content,
    #     'business_name': post.business_name,
    #     'status': post.status,
    #     'created_at': post.created_at.isoformat(),
    #     'updated_at': post.updated_at.isoformat(),
    #     'image_url': post.base64_image
    # } for post in posts]

    if request.GET.get('is_generate_content') == 'False':
        formatted = []
        for post in posts_data:
            try:
                formatted.extend(format_post_data(post))
            except Exception as ex:
                print(ex)
        return success_response(formatted)

    return success_response(posts_data)


@csrf_exempt
@require_http_methods(["GET"])
@token_required
def get_post_view(request, post_id):
    """Get a specific post"""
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
    """Delete a specific post"""
    try:
        post = Post.objects.get(id=post_id, user=request.user)
        post.delete()
        return success_response({}, message='Post deleted successfully')
    except Post.DoesNotExist:
        return error_response('Post not found', status=404)


# ==================== CREDIT MANAGEMENT ====================

@csrf_exempt
@require_http_methods(["PUT"])
@token_required
def update_user_credits_view(request, user_id):
    """Admin-only update user credits"""
    if not request.user.is_staff:
        return error_response('Unauthorized. Admin access required.', status=403)

    data = parse_json_body(request)
    if not data or 'credits' not in data:
        return error_response('Credits field required.')

    try:
        profile = UserProfile.objects.get(user__id=user_id)
    except UserProfile.DoesNotExist:
        return error_response('User profile not found.', status=404)

    profile.credits = data['credits']
    profile.save()

    return success_response({'user_id': user_id, 'credits': profile.credits}, message='Credits updated successfully')


@csrf_exempt
@require_http_methods(["POST"])
@token_required
def request_credits_view(request):
    """User requests more credits (notifies admin)"""
    data = parse_json_body(request)
    message = data.get('message', 'User requested more credits')

    user = request.user
    profile = user.profile

    send_mail(
        subject='Credit Request',
        message=f'User: {user.username}\nEmail: {user.email}\nCredits left: {profile.credits}\nMessage: {message}',
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=['admin@yourapp.com'],  # Replace with your admin email
        fail_silently=False,
    )

    return success_response({}, message='Your request has been sent to the admin.')


@csrf_exempt
@require_http_methods(["GET"])
@token_required
def user_credits(request):
    """Get available user credits"""
    credits = request.user.profile.credits
    return success_response({"credits": credits})


# ==================== SUGGESTIONS ====================

@csrf_exempt
@require_http_methods(["GET"])
@token_required
def get_suggestions_user(request):
    """Get daily suggestions for users"""
    try:
        profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        return error_response('Profile not found. Please create a profile first.', status=404)

    goals = Goal.objects.filter(user=request.user)
    generate_new = request.GET.get('generate')

    if not generate_new and goals.exists():
        available_goals = {"goals": []}
        for goal in goals.all():
            topic_list = [t.topic_text for t in Topic.objects.filter(goal=goal).all()]
            available_goals['goals'].append({
                "goal": goal.goal_text,
                "topics": topic_list
            })
        return success_response(available_goals)

    # Generate new suggestions
    suggested_goals = suggest_topics_for_user({
        "business_name": profile.business_name,
        "business_info": profile.business_information
    })

    for goal in suggested_goals["data"]["goals"]:
        goal_obj = Goal(user=request.user, goal_text=goal['goal'])
        goal_obj.save()
        for topic_text in goal["topics"]:
            Topic(goal=goal_obj, topic_text=topic_text).save()

    profile.credits -= 1
    profile.save()

    return success_response(suggested_goals['data'])


# ==================== ONBOARDING CHATBOT ====================

@csrf_exempt
def onboarding_chatbot_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST allowed"}, status=405)

    data = json.loads(request.body.decode("utf-8"))
    user_message = data.get("message", "")
    session_id = data.get("session_id", "default")

    if session_id not in session_memory:
        session_memory[session_id] = [{"role": "system", "content": SYSTEM_PROMPT}]

    session_memory[session_id].append({"role": "user", "content": user_message})

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=session_memory[session_id],
        max_tokens=500,
        temperature=0.7,
    )

    bot_reply = response.choices[0].message.content
    session_memory[session_id].append({"role": "assistant", "content": bot_reply})

    extracted_json = None
    try:
        start = bot_reply.find("{")
        end = bot_reply.rfind("}") + 1
        if start != -1 and end != -1:
            extracted_json = json.loads(bot_reply[start:end])
    except Exception:
        extracted_json = None

    return JsonResponse({
        "response": bot_reply,
        "data": extracted_json
    })


# ==================== LOGO UPLOAD ====================

@csrf_exempt
@require_http_methods(["POST"])
@token_required
def upload_logo_view(request):
    file = request.FILES.get("logo")
    if not file:
        return error_response("Please upload a file named 'logo'")

    if file.content_type != "image/png":
        return error_response("Only PNG files are allowed")

    url = upload_logo(file)

    try:
        profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        return error_response("Please complete your profile first before uploading logo.")

    profile.logo_url = url
    profile.save()

    return success_response({"logo_url": url}, message="Logo uploaded successfully")


# ==================== CAROUSEL POST GENERATION ====================

@csrf_exempt
@require_http_methods(["POST"])
@token_required
def generate_carousel_post_view(request):
    """Generate a carousel post (4 images + platform captions)"""
    data = parse_json_body(request)
    if not data or 'topic' not in data:
        return error_response('Topic is required')

    topic = data['topic']
    language = data.get('language', 'english').lower()

    try:
        profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        return error_response('Profile not found. Please create a profile first.', status=404)

    if profile.credits <= 0:
        return error_response('You have no credits left. Please request more credits.', status=403)

    generated_content,token_text = generate_social_post(
        business_name=profile.business_name,
        business_info=profile.business_information,
        topic=topic,
        language = language
    )

    try:
        image_urls = generate_carousel_images(topic)
    except Exception as e:
        return error_response(f"Image generation failed: {str(e)}", status=500)

    if not image_urls or len(image_urls) < 4:
        return error_response("Expected 4 images but got fewer.", status=500)

    profile.credits -= 1
    profile.save()

    post = Post.objects.create(
        user=request.user,
        topic=topic,
        generated_content=generated_content,
        business_name=profile.business_name,
        business_info=profile.business_information,
        status='generated',
        # base64_image=image_urls[0],
    )
    for img in image_urls:
        PostImages.objects.create(post=post,image_url=img)
    post_data = {
        'id': post.id,
        'topic': post.topic,
        'generated_content': post.generated_content,
        'business_name': post.business_name,
        'status': post.status,
        'created_at': post.created_at.isoformat(),
        'image_urls': image_urls,
        'remaining_credits': profile.credits
    }

    return success_response(post_data, message='Post generated successfully')
