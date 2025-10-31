import os

from openai import OpenAI
import base64
from dotenv import load_dotenv
import uuid
from .upload_images_cloud import upload_image

# Load API key
load_dotenv()
# Initialize client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
temp_path = os.getenv('TEMP_PATH')


def generate_prompt_image(content, topic):
    prompt = f"Generate a prompt for the topic : {topic} and content :{content} , keep it attractive and eye catching with 3-4 words only in the image."
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],

    )

    return response.choices[0].message.content


def generate_simple_image(prompt,topic):
    # return "https://res.cloudinary.com/dmzm7wpfu/image/upload/v1761378216/Thought-fo.png"
    # Prompt for the image
    # prompt = prompt

    # Generate image
    result = client.images.generate(
        model="gpt-image-1",
        prompt=prompt,
        size="1024x1024",  # or "512x512", "256x256"
        quality="medium",  # use "hd" for higher quality (costs more)
        n=1
    )

    # Extract and save the image
    image_base64 = result.data[0].b64_json
    image_bytes = base64.b64decode(image_base64)
    image_name = f"{uuid.uuid4()}.png"
    with open(os.path.join(temp_path, image_name), "wb") as f:
        f.write(image_bytes)

    image_url = upload_image(os.path.join(temp_path, image_name),topic[:10].replace(" ","-"))
    return image_url


def generate_custom_image(logo_path: str, context: str, output_file: str = "generated_output_logo_rajasthan_2.png"):
    """
    Generate an image using GPT-Image-1 by combining a business logo with a given context prompt.
    """

    # Open the logo image

    # Combine context with creative guidance
    prompt = f"""
   Remove the phone border from this image and keep rest of it as it is. """

    # Generate the image using GPT-Image-1
    result = client.images.edit(
        model="gpt-image-1",
        prompt=prompt,
        size="1024x1024",
        image=[open(logo_path, 'rb')],
        n=1
    )
    # result = client.images.generate(
    #     model="gpt-image-1",
    #     prompt=prompt,
    #     size="1024x1024",
    #
    #     n=1
    # )
    # Decode and save output image
    image_base64 = result.data[0].b64_json
    image_bytes = base64.b64decode(image_base64)

    with open(output_file, "wb") as f:
        f.write(image_bytes)

    print(f"✅ Image generated and saved as '{output_file}'")

# # Example usage:
# generate_custom_image(
#     logo_path="Hyper-real Rajasthan_ Cities, culture, nature, architecture, and people blended in one detailed, vibrant scene for iPhone wallpaper.png",
#     context="Codegrameen show casing their talent in AI and Web development to attract sales on linkedin"
# )
