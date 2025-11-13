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
from .carousel_img_gen import generate_carousel_images


from .image_generation import generate_simple_image, generate_prompt_image
from .models import UserProfile, Post, Goal, Topic
from .text_generation import generate_social_post
from .email_service import  send_welcome_email_task  # ✅ Add this importatthe top
from django.core.mail import send_mail
from django.conf import settings
from .suggest_ideas import suggest_topics_for_user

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
    print(data)
    if not data:
        return error_response('Invalid JSON data')

    business_name = data.get('business_name')
    business_information = data.get('business_information')

    if not business_name or not business_information:
        return error_response('Business name and information are required')

    # ✅ Create or update profile
    profile, created = UserProfile.objects.update_or_create(
        user=request.user,
        defaults={
            'business_name': business_name,
            'business_information': business_information,
            'industry': data.get('industry', ''),
            'target_audience': data.get('target_audience', ''),
        }
    )
    print("profile created", profile.id)
    # ✅ Send welcome email only if this is a new profile
    if created:
        print("📧 Sending welcome email...")

        # Safely extract user info
        user_email = getattr(request.user, "email", None)
        user_name = getattr(request.user, "username", "User")

        print("📨 To:", user_email)
        print("👤 Username:", user_name)

        if user_email:
            send_welcome_email_task(user_email, user_name)
        else:
            print("⚠️ No email found for this user — skipping email send.")

    # ✅ Prepare response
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

from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

@csrf_exempt
@require_http_methods(["PATCH"])
@token_required
def update_profile_view(request):
    """
    Partially update user profile.
    Expected JSON (only fields to be updated):
    {
        "business_name": "New Name",
        "business_information": "Updated info",
        "industry": "New Industry",
        "target_audience": "New Audience"
    }
    """
    data = parse_json_body(request)
    if not data:
        return error_response('Invalid JSON data')

    try:
        profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        return error_response('Profile not found', status=404)

    # ✅ Update only fields that are provided
    allowed_fields = ["business_name", "business_information", "industry", "target_audience"]
    updated_fields = []

    for field in allowed_fields:
        if field in data:
            setattr(profile, field, data[field])
            updated_fields.append(field)

    if not updated_fields:
        return error_response('No valid fields provided for update')

    profile.save(update_fields=updated_fields + ['updated_at'])

    profile_data = {
        'id': profile.id,
        'business_name': profile.business_name,
        'business_information': profile.business_information,
        'industry': profile.industry,
        'target_audience': profile.target_audience,
        'created_at': profile.created_at.isoformat(),
        'updated_at': profile.updated_at.isoformat(),
    }

    return success_response(profile_data, message='Profile updated successfully')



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
    # Get user profile
    try:
        profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        return error_response('Profile not found. Please create a profile first.', status=404)

    # ✅ Check credits before allowing post generation
    if profile.credits <= 0:
        return error_response('You have no credits left. Please request more credits.', status=403)

    # Generate post content (this is where you'd integrate AI/LLM)
    # For now, creating a template-based post
    generated_content, generated_image_url = generate_post_content(
        topic=topic,
        business_name=profile.business_name,
        business_info=profile.business_information,
        industry=profile.industry,
        target_audience=profile.target_audience
    )
    # ✅ Deduct 1 credit
    profile.credits -= 1
    profile.save()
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
        'image_url': generated_image_url,
        'remaining_credits': profile.credits  # ✅ Add this
    }

    return success_response(post_data, message='Post generated successfully')


def format_post_data(post):
    # Convert created_at to readable local time
    utc_dt = datetime.fromisoformat(post["created_at"].replace("Z", "+00:00"))
    local_tz = pytz.timezone("Asia/Kolkata")  # your preferred timezone
    local_dt = utc_dt.astimezone(local_tz)
    if post.get('image_url', "") == "url_test":
        post['image_url'] = "https://res.cloudinary.com/dmzm7wpfu/image/upload/v1761378216/Thought-fo.png"

    scheduled_date = local_dt.strftime("%d %b %Y")  # e.g., "25 Oct 2025"
    scheduled_time = local_dt.strftime("%I:%M %p")  # e.g., "03:26 PM"

    platform_posts = []
    for platform, content in post["generated_content"].items():
        temp_post_id = str(post["id"])
        if platform == 'instagram':
            temp_post_id = str(post["id"] + 1000000)
        if platform == 'facebook':
            temp_post_id = str(post["id"] + 2000000)
        if platform == 'linkedin':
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
        'image_url': post.base64_image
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

Industry: {industry or 'Find on basis of Business Information'}
Target Audience: {target_audience or 'Find on basis of Business Information'}

---

This is a generated post. You can integrate OpenAI, Claude, or any other LLM API here to generate more sophisticated content based on the topic and business information.

To integrate AI:
1. Install: pip install openai
2. Add API key to settings
3. Replace this function with actual AI generation
"""
    content = generate_social_post(business_name, business_info, topic)
    image_prompt = generate_prompt_image(content, topic)
    image_url = generate_simple_image(image_prompt, topic)
    return content, image_url


# here(1)
@csrf_exempt
@require_http_methods(["PUT"])
@token_required
def update_user_credits_view(request, user_id):
    """
    Admin-only endpoint to update user credits manually.
    Expected JSON: { "credits": 10 }
    """
    # Optional: only allow admin users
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


# here(2)

@csrf_exempt
@require_http_methods(["POST"])
@token_required
def request_credits_view(request):
    """
    User requests more credits (notifies admin)
    """
    data = parse_json_body(request)
    message = data.get('message', 'User requested more credits')

    user = request.user
    profile = user.profile

    # Send email to admin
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
    """
    Get available user credits
    """

    credits = request.user.profile.credits
    return success_response({"credits": credits})


@csrf_exempt
@require_http_methods(["GET"])
@token_required
def get_suggestions_user(request):
    """
    Get daily suggestions for users and store in the database as well
    """
    # print(request)
    try:
        profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        return error_response('Profile not found. Please create a profile first.', status=404)
    goals = Goal.objects.filter(user=request.user)
    try:
        generate_new = request.GET['generate']
    except:
        generate_new = None
    if not generate_new:
        if goals:
            available_goals = {"goals":[]}
            for goal in goals.all():

                topic = Topic.objects.filter(goal=goal).all()
                topics = [t.topic_text for t in topic]
                available_goals['goals'].append({
                    "goal": goal.goal_text,
                    "topics": topics
                })
                print(topic)
            return success_response(available_goals)
    business_name = request.user.profile.business_name
    business_info = request.user.profile.business_information
    suggested_goals = suggest_topics_for_user({"business_name":business_name,"business_info":business_info})
    for goal in suggested_goals["data"]["goals"]:
        goal_data = Goal(user=request.user,goal_text=goal['goal'])
        goal_data.save()

        for topic in goal["topics"]:
            topic = Topic(goal=goal_data,topic_text=topic)
            topic.save()
            # print(topic)
    profile.credits -= 1
    profile.save()
    return success_response(suggested_goals['data'])

import os
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from openai import OpenAI

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# In-memory conversation storage (use Redis or DB for production)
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



@csrf_exempt
def onboarding_chatbot_view(request):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST allowed"}, status=405)

    data = json.loads(request.body.decode("utf-8"))
    user_message = data.get("message", "")
    session_id = data.get("session_id", "default")

    if session_id not in session_memory:
        session_memory[session_id] = [{"role": "system", "content": SYSTEM_PROMPT}]

    # Append user message
    session_memory[session_id].append({"role": "user", "content": user_message})

    # Get GPT response
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=session_memory[session_id],
        max_tokens=500,
        temperature=0.7,
    )

    bot_reply = response.choices[0].message.content
    session_memory[session_id].append({"role": "assistant", "content": bot_reply})

    # Try extracting JSON if available
    extracted_json = None
    try:
        start = bot_reply.find("{")
        end = bot_reply.rfind("}") + 1
        if start != -1 and end != -1:
            json_text = bot_reply[start:end]
            extracted_json = json.loads(json_text)
    except Exception:
        extracted_json = None

    return JsonResponse({
        "response": bot_reply,
        "data": extracted_json
    })



from .models import UserProfile
from .logo_upload import upload_logo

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


# --- add near your other imports ---
from .carousel_img_gen import generate_carousel_images

@csrf_exempt
@require_http_methods(["POST"])
@token_required
def generate_carousel_post_view(request):
    """
    Generate a carousel post:
    - platform-specific captions/hashtags (Instagram, Facebook, LinkedIn)
    - four image slide URLs
    Body: { "topic": "..." }
    """
    data = parse_json_body(request)
    if not data:
        return error_response('Invalid JSON data')

    topic = data.get('topic')
    if not topic:
        return error_response('Topic is required')

    # get profile
    try:
        profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        return error_response('Profile not found. Please create a profile first.', status=404)

    # check credits
    if profile.credits <= 0:
        return error_response('You have no credits left. Please request more credits.', status=403)

    # 1) platform-specific content (captions, hashtags, image_prompt)
    generated_content = generate_social_post(
        business_name=profile.business_name,
        business_info=profile.business_information,
        topic=topic
    )

    # 2) four carousel images
    try:
        image_urls = generate_carousel_images(topic)  # returns list of 4 urls
    except Exception as e:
        return error_response(f"Image generation failed: {str(e)}", status=500)

    if not image_urls or len(image_urls) < 4:
        return error_response("Expected 4 images but got fewer.", status=500)

    # deduct credit
    profile.credits -= 1
    profile.save()

    # save a Post (store first image so you don't need a migration)
    post = Post.objects.create(
        user=request.user,
        topic=topic,
        generated_content=generated_content,
        business_name=profile.business_name,
        business_info=profile.business_information,
        status='generated',
        base64_image=image_urls[0],  # keep first image in existing field
    )

    post_data = {
        'id': post.id,
        'topic': post.topic,
        'generated_content': post.generated_content,  # has captions/hashtags/image_prompt per platform
        'business_name': post.business_name,
        'status': post.status,
        'created_at': post.created_at.isoformat(),
        'image_urls': image_urls,                     # ← all 4 urls here
        'remaining_credits': profile.credits
    }

    return success_response(post_data, message='Post generated successfully')
