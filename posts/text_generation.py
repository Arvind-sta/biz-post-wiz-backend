import json
import os
from openai import OpenAI
from dotenv import load_dotenv

# Load API key
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def generate_social_post(business_name, business_info, topic, language='english'):
    """
    Generates social media posts for Instagram, Facebook, and LinkedIn
    in 'english', 'hindi', or 'hinglish'.
    """

    # Validate language
    language = language.lower()
    if language not in ['english', 'hindi', 'hinglish']:
        language = 'english'

    prompt = f"""
You are a professional social media strategist and content creator.

Create platform-specific social media posts for:
- Business Name: {business_name}
- Business Info: {business_info}
- Topic: {topic}

Generate the content in **{language}**.

Before writing, understand that each platform serves a different business goal and audience:

1. Instagram
   - Goal: Brand awareness, emotional connection
   - Tone: Short, visual, engaging
   - CTA: “Tag a friend”, “Share this tip”, etc.

2. Facebook
   - Goal: Community engagement & conversations
   - Tone: Friendly, conversational
   - CTA: “Tell us your thoughts”, “Comment below”, etc.

3. LinkedIn
   - Goal: Authority, professionalism, insights
   - Tone: Expert, thought-leadership style
   - CTA: “Share your opinion”, “Let’s collaborate”.

Generate platform-tailored content.

Output ONLY this JSON:
{{
    "instagram": {{
        "caption": "...",
        "hashtags": "...",
        "image_prompt": "..."
    }},
    "facebook": {{
        "caption": "...",
        "hashtags": "...",
        "image_prompt": "..."
    }},
    "linkedin": {{
        "caption": "...",
        "hashtags": "...",
        "image_prompt": "..."
    }}
}}
"""

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )

    return json.loads(response.choices[0].message.content)



# ============================================================
# ✅ ADD THIS FUNCTION — This is the missing part you asked for
# ============================================================

def generate_post_content(topic, business_name, business_info, industry, target_audience, language='english'):
    """
    Wrapper that:
    - Calls generate_social_post()
    - Retrieves image prompt
    - Returns full content + image prompt
    """

    result = generate_social_post(
        business_name=business_name,
        business_info=business_info,
        topic=topic,
        language=language
    )

    # We keep using Instagram's image prompt
    image_prompt = result["instagram"]["image_prompt"]

    return result, image_prompt
