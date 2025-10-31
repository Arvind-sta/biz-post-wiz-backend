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

    prompt = fprompt = f"""
You are a professional social media strategist and content creator.

Create platform-specific social media posts for:
- Business Name: {business_name}
- Business Info: {business_info}
- Topic: {topic}

Before writing, understand that each platform serves a different business goal and audience:

1. **Instagram**
   - Goal: Build brand awareness and emotional connection based on the business info.
   - Audience: Consumers and lifestyle-oriented followers based on the business info.
   - Tone: Visual, emotional, engaging, short sentences.
   - Content Style: Relatable stories, behind-the-scenes, reels, product visuals.
   - CTA examples: “Tag a friend”, “Share this tip”, “Follow for more”.

2. **Facebook**
   - Goal: Build community engagement and encourage conversations based on the business info.
   - Audience: General audience including loyal customers and community members based on the business info.
   - Tone: Friendly, conversational, slightly longer captions.
   - Content Style: Stories, updates, product highlights, polls, customer testimonials.
   - CTA examples: “Tell us your thoughts”, “Comment below”, “Share your experience”.

3. **LinkedIn**
   - Goal: Establish authority, attract professionals, build trust, and generate leads based on the business info.
   - Audience: Professionals, partners, decision-makers based on the business info.
   - Tone: Insightful, credible, thought-leadership style.
   - Content Style: Industry insights, business impact, innovation, success stories.
   - CTA examples: “Connect to learn more”, “Share your opinion”, “Let’s collaborate”.

Generate unique content for each platform that aligns with its **goal**, **audience**, and **tone**.

Output in this JSON format:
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

Rules:
- Avoid repeating the same caption across platforms; tailor each to its strategy.
- Hashtags should match the platform norms (e.g., more hashtags for Instagram, fewer for LinkedIn).
"""


    if not is_tech:
        prompt += "\n⚠️ Note: Skip LinkedIn post for non-tech businesses."

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )

    return json.loads(response.choices[0].message.content)


