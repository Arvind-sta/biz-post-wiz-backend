# posts/_suggest.py
import json
import os
import re

from django.conf import settings
from perplexity import Perplexity
import logging
from dotenv import load_dotenv

load_dotenv()
PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY", "")
PERPLEXITY_MODEL = "sonar-pro"  # or any other available model


# logger = logging.getLogger(__name__)
def build_query(business_name: str, business_info: str, goal: str):
    """
    Build a smart query to send to Perplexity.
    """
    query = (
        f"Generate 5 creative social media post ideas for the business '{business_name}'. "
        f"This business is about: {business_info}. "
        f"Their main goal on social media is: {goal}. "
        f"Each idea should be short, catchy, and relevant to this goal."
    )
    return query


def build_prompt(business_name: str, business_info: str):
    prompt = f"""
    You are a social media marketing strategist.

Given the following business details, identify the most impactful social media marketing goals and related post topics.

Business Name: {business_name}
Business Information: {business_info}

Your task:
1. Suggest 3 SMART (Specific, Measurable, Achievable, Relevant, Time-bound) marketing goals tailored to this business.
2. For each goal, list 3–5 specific post topics or content ideas that will help achieve that goal.
3. Ensure the topics are unique, engaging, and relevant to the business type and audience.
4. Output the response in JSON format with this structure:
"""+""" {
  "success": true,
  "data": {
    "goals": [
      {
        "goal": "<goal_1>",
        "topics": ["<topic_1>", "<topic_2>", "<topic_3>"]
      },
      {
        "goal": "<goal_2>",
        "topics": ["<topic_1>", "<topic_2>", "<topic_3>"]
      },
      {
        "goal": "<goal_3>",
        "topics": ["<topic_1>", "<topic_2>", "<topic_3>"]
      }
    ]
  }
}
    """
    return prompt


def extract_ideas(text: str):
    """
    Clean the Perplexity text output into a list of ideas.
    """
    lines = [l.strip(" -•\t") for l in text.splitlines() if l.strip()]
    cleaned = []
    for ln in lines:
        cleaned.append(ln.lstrip("0123456789.)- ").strip())
    return [c for c in cleaned if len(c) > 3]
def parse_json_safely(text: str):
    """
    Cleans and parses JSON reliably, even if wrapped in code fences or text.
    """
    # Extract JSON part using regex (handles markdown fences, extra text, etc.)
    json_match = re.search(r'\{.*\}', text, re.DOTALL)
    if not json_match:
        raise ValueError("No JSON object found in response.")
    cleaned_text = json_match.group(0)

    # Try loading JSON safely
    try:
        return json.loads(cleaned_text)
    except json.JSONDecodeError as e:
        # Try minor repairs if commas or quotes are missing
        print(f"JSON decode error: {e}")
        repaired = cleaned_text.replace("'", '"')
        return json.loads(repaired)

def suggest_topics_for_user(user):
    """
    Main function to get topic ideas from Perplexity based on business info and goal.
    """
    # Fetch user profile data
    business_name = user['business_name'] or "Unknown Business"
    business_info = user['business_info'] or "General business"

    query = build_prompt(business_name, business_info)
    client = Perplexity(api_key=PERPLEXITY_API_KEY)
    try:
        response = client.chat.completions.create(
            model=PERPLEXITY_MODEL,
            messages=[
                {"role": "system", "content": "You are a creative social media strategist."},
                {"role": "user", "content": f"{query}\n\nReturn only valid JSON."},
            ],
        )
        raw_content = response.choices[0].message.content
        return parse_json_safely(raw_content)

        # return content_json
    except Exception as e:
        # logger.exception("Perplexity API failed")
        return ["Boost your business visibility online.",
                "Share your success story with your audience.",
                "Highlight a customer testimonial.",
                "Post about your latest product.",
                "Educate your followers with industry tips."]


if __name__ == '__main__':
    print(suggest_topics_for_user({"business_name":"CodeGrameen","business_info":"IT company in Rewari , just started a 1 month back , working new startup ideas"}))
