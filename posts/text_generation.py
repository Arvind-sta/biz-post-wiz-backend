import json
import os
from openai import OpenAI
from dotenv import load_dotenv

# Load API key
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def generate_social_post(business_name, business_info, topic, language='english'):
    """
    Generates platform-wise social media posts
    AND returns total tokens used as token_text.
    """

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

1. Instagram → short, visual, engaging
2. Facebook  → conversational, story-style
3. LinkedIn  → professional, insight-driven

Return ONLY this JSON:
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

    # Call OpenAI API
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )

    # JSON output
    result_json = json.loads(response.choices[0].message.content)

    # ✅ Total tokens used
    token_text = response.usage.total_tokens

    return result_json, token_text



# ======================================================
# Wrapper function (unchanged, but now passes token_text)
# ======================================================

# def generate_post_content(topic, business_name, business_info, industry, target_audience, language='english'):
#     """
#     Generates social post content and retrieves Instagram image prompt.
#     Handles API errors and JSON parsing issues gracefully.
#     Returns:
#       - result (dict): platform-specific post content
#       - image_prompt (str): prompt for generating images
#       - token_text (int): total tokens used (or 0 if error)
#     """
#     try:
#         result, token_text = generate_social_post(
#             business_name=business_name,
#             business_info=business_info,
#             topic=topic,
#             language=language
#         )
#     except Exception as e:
#         # Catch API errors
#         print(f"Error generating social post: {e}")
#         result = {
#             "instagram": {"caption": "", "hashtags": "", "image_prompt": ""},
#             "facebook": {"caption": "", "hashtags": "", "image_prompt": ""},
#             "linkedin": {"caption": "", "hashtags": "", "image_prompt": ""}
#         }
#         token_text = 0
#
#     # Ensure we have a valid Instagram image prompt
#     image_prompt = ""
#     try:
#         image_prompt = result.get("instagram", {}).get("image_prompt", "")
#     except Exception:
#         image_prompt = ""
#
#     return result, image_prompt, token_text
#
