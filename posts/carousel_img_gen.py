# posts/carousel_img_gen.py
import os
import uuid
from typing import List

from dotenv import load_dotenv
from .text_generation import generate_social_post


# --- OpenAI (text/headings) ---
from openai import OpenAI

# --- Google Gen AI (Gemini images) ---
# NOTE: use the new SDK: `pip install google-genai`
from google.genai import Client 

# --- Cloud upload helper (you already have this) ---
# it should expose: upload_image(local_path: str, public_id: str) -> str (URL)
from .upload_images_cloud import upload_image


# ================== ENV & CLIENTS ==================
load_dotenv()

# OpenAI client
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Gemini client
gemini_client = Client(api_key=os.getenv("GEMINI_API_KEY"))


# Temp directory to write images before upload
DEFAULT_TEMP = os.path.join(os.path.dirname(__file__), "temp_files")
TEMP_PATH = os.getenv("TEMP_PATH") or DEFAULT_TEMP
os.makedirs(TEMP_PATH, exist_ok=True)


# ================== HELPERS ==================
def _make_unique_name(prefix: str) -> str:
    safe = prefix[:18].strip().replace(" ", "-")
    return f"{safe}-{uuid.uuid4().hex[:8]}"

def _detect_business_category(topic: str) -> str:
    """
    Classify the business type from the topic.
    """
    prompt = f"""
Classify the business type described by this text:

"{topic}"

Return ONLY one label (no explanation):
Clothing Brand
Coaching Center
School
Restaurant
Salon / Beauty
Gym / Fitness
Real Estate
Tech / Software
Services Business
Manufacturing / Factory
Food / Snacks
Jewelry / Boutique
Other Business
"""

    resp = openai_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
    )

    return resp.choices[0].message.content.strip()

def _generate_headings(topic: str) -> List[str]:
    """
    Generate strong marketing headings based on true business category.
    """
    category = _detect_business_category(topic)

    prompt = f"""
Create 4 short promotional carousel slide headings for a business.

BUSINESS CATEGORY: {category}
TOPIC: "{topic}"

Rules:
- Each heading must be 3–6 words.
- Tone must match the business category.
- Must attract customers and build trust.
- Must not sound generic or educational unless the category is School.

Format EXACTLY:
1) Heading
2) Heading
3) Heading
4) Heading
"""

    resp = openai_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
    )

    lines = [ln.strip() for ln in resp.choices[0].message.content.splitlines() if ") " in ln]
    return [ln.split(") ", 1)[1].strip() for ln in lines][:4]



def _build_slide_prompts(topic: str, headings: List[str]) -> List[str]:
    category = _detect_business_category(topic)

    base_style = f"""
Instagram business promotional carousel.
Business Type: {category}
Topic: "{topic}"

Visual Style:
- Modern, premium, brand-quality
- Realistic photography style
- Clean composition, readable text
- No cartoons, no clip-art, no childish elements
"""

    business_visual_guides = {
        "Clothing Brand": "Show models wearing clothing in real lifestyle environments, stylish poses, fabric texture visible.",
        "Coaching Center": "Show motivated young learners, mentor guidance, study materials—but NOT classroom unless necessary.",
        "School": "Show happy students, campus environment, teachers guiding with confidence and respect.",
        "Restaurant": "Show delicious food, warm hospitality, table ambiance, close-up serving visuals.",
        "Salon / Beauty": "Show makeover results, clean studio interior, soft lighting, elegant personality.",
        "Gym / Fitness": "Show strength, energy, workout scenes, motivational lighting.",
        "Real Estate": "Show building exteriors, well-decorated interiors, luxury lifestyle visuals.",
        "Tech / Software": "Show interface mockups, modern work environment, confident professionals.",
        "Services Business": "Show professional presentation, friendly consultation scenes, trust-building vibe.",
        "Other Business": "Show brand values and commercial identity visually."
    }

    style_hint = business_visual_guides.get(category, business_visual_guides["Other Business"])

    slides = [
        ("Hook / Attraction", style_hint),
        ("Brand Story / Trust", style_hint),
        ("Benefits / Why Choose Us", style_hint),
        ("Call to Action (CTA)", style_hint),
    ]

    prompts = []
    for i, (role, visual_hint) in enumerate(slides):
        prompts.append(f"""
{base_style}

Slide Purpose: {role}
Headline: "{headings[i]}"

Visual Direction:
{visual_hint}

Rules:
- Must match BUSINESS TYPE exactly.
- Do not default to education visuals unless the category = School.
- Keep scene realistic and emotionally appealing.
""".strip())
    return prompts

# ================== PUBLIC API ==================
def generate_carousel_images(topic: str) -> List[str]:
    """
    Generates 4 on-topic images with Gemini and returns their uploaded URLs.
    """
    # 1) Generate headings (OpenAI)
    headings = _generate_headings(topic)

    # 2) Build slide prompts
    slide_prompts = _build_slide_prompts(topic, headings)

    urls: List[str] = []

    for prompt in slide_prompts:
        # 3) Generate image with Gemini Vision/Image Model
        response = gemini_client.models.generate_content(
            model="gemini-2.5-flash-image",
            contents=[prompt],
        )

        image_saved = False

        # 4) Extract image parts
        for part in response.parts:
            if getattr(part, "inline_data", None):
                image = part.as_image()  # Convert to PIL.Image

                # Save to temp path
                filename = f"{uuid.uuid4().hex}.png"
                filepath = os.path.join(TEMP_PATH, filename)
                image.save(filepath)   # ✅ FIXED

                # Upload to cloud storage
                public_id = _make_unique_name(topic)
                url = upload_image(filepath, public_id)
                urls.append(url)

                image_saved = True
                break

        if not image_saved:
            raise ValueError("Gemini did not return an image. Check prompt or API key.")

    return urls
