import json
import os
from openai import OpenAI
from dotenv import load_dotenv

# Load API key
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def generate_social_post(business_name, business_info, topic):
    """
    Generates social media posts for Instagram, Facebook, and LinkedIn.
    If not tech-related, only Instagram and Facebook posts are created.
    """
    is_tech = "tech" in business_info.lower() or "technology" in topic.lower()

    prompt = f"""
    You are a professional social media content creator.
    Create engaging social media posts for:
    - Business Name: {business_name}
    - Business Info: {business_info}
    - Topic: {topic}

    Output JSON with the following structure:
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

    If the business is not tech-related, generate only Instagram and Facebook posts.
    For tech-related businesses, include LinkedIn too.
    """

    if not is_tech:
        prompt += "\n⚠️ Note: Skip LinkedIn post for non-tech businesses."

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )

    return json.loads(response.choices[0].message.content)


