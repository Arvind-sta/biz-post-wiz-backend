import os
from PIL import Image, ImageDraw, ImageFont
import requests
from io import BytesIO
from openai import OpenAI
import base64
from dotenv import load_dotenv
import uuid
from .upload_images_cloud import upload_image
from posts.models import UserProfile

# Load API key
load_dotenv()
# Initialize client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
temp_path = os.getenv('TEMP_PATH')


def generate_prompt_image(content, topic):
    prompt = (
        f"Generate a prompt for the topic : {topic} and content : {content}, "
        f"keep it attractive and eye catching with 3-4 words only in the image."
    )

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
    )

    return response.choices[0].message.content


def generate_simple_image(prompt, topic,logo_path_url,address):
    # Generate image
    result = client.images.generate(
        model="gpt-image-1",
        prompt=prompt,
        size="1024x1024",
        quality="medium",
        n=1
    )

    # Extract & save
    image_base64 = result.data[0].b64_json
    image_bytes = base64.b64decode(image_base64)
    image_name = f"{uuid.uuid4()}.png"
    file_path = os.path.join(temp_path, image_name)

    with open(file_path, "wb") as f:
        f.write(image_bytes)

    # Add local logo (optional)
    # add_logo_to_image(file_path, logo_url="C:\\Users\\navit\\Downloads\\logo.jpg")

    input_image_path = file_path
    # logo_path_or_url = "C:\\Users\\navit\\Downloads\\logo.jpg"  # Local logo or URL
    # address_text = ("123 Main Street, City ,123 Main Street\n"
    #                 "Rewari _123401 , Haryana")  # Footer address text

    # Call the function
    add_footer(input_image_path, logo_url=logo_path_url, business_address=address)

    # Upload final image
    image_url = upload_image(
        file_path,
        topic[:10].replace(" ", "-")
    )

    token_image = result.usage.total_tokens
    return image_url, token_image


# def add_logo_to_image(base_file_path, logo_url=None):
#     """
#     Adds a local logo image to the bottom-left corner of an existing image.
#     Only used for simple image generation.
#     Safely does nothing if logo_url is None.
#     """
#     if not logo_url:
#         print("ℹ️ No logo provided — skipping logo overlay.")
#         return
#
#     try:
#         base_image = Image.open(base_file_path).convert("RGBA")
#         logo_image = Image.open(logo_url).convert("RGBA")
#
#         # Resize logo
#         max_width = 180
#         ratio = max_width / logo_image.width
#         new_height = int(logo_image.height * ratio)
#         logo_image = logo_image.resize((max_width, new_height))
#
#         # Bottom-left coordinates
#         padding = 25
#         x_pos = padding
#         y_pos = base_image.height - logo_image.height - padding
#
#         # Paste logo with transparency
#         base_image.paste(
#             logo_image,
#             (x_pos, y_pos),
#             logo_image
#         )
#
#         base_image.save(base_file_path)
#         print("✅ Local logo added successfully at bottom-left.")
#
#     except Exception as e:
#         print("⚠️ Failed to add local logo:", e)



def generate_custom_image(
        logo_path: str,
        context: str,
        output_file: str = "generated_output_logo_rajasthan_2.png",
        business_logo_url: str = None,
        business_address: str = ""
):
    """
    Generate an image using GPT-Image-1 by editing the input image.
    After generation, add (1) business logo top-right and (2) address footer.
    """

    # === STEP 1 — GPT Edit ===
    prompt = """
    Remove the phone border from this image and keep rest of it as it is.
    """

    result = client.images.edit(
        model="gpt-image-1",
        prompt=prompt,
        size="1024x1024",
        image=[open(logo_path, 'rb')],
        n=1
    )

    # Save GPT output
    image_base64 = result.data[0].b64_json
    image_bytes = base64.b64decode(image_base64)

    with open(output_file, "wb") as f:
        f.write(image_bytes)

    print(f"✅ Image generated and saved as '{output_file}'")

    # === STEP 2 — Add branding ===
    try:
        base_image = Image.open(output_file).convert("RGBA")
        draw = ImageDraw.Draw(base_image)

        # ---- Add Business Logo (Top Right) ----
        if business_logo_url:
            try:
                response = requests.get(business_logo_url)
                logo_img = Image.open(BytesIO(response.content)).convert("RGBA")

                # Resize
                max_width = 180
                ratio = max_width / logo_img.width
                logo_img = logo_img.resize((max_width, int(logo_img.height * ratio)))

                padding = 30
                base_image.paste(
                    logo_img,
                    (base_image.width - logo_img.width - padding, padding),
                    logo_img
                )

            except Exception as e:
                print("⚠️ Failed to load overlay logo:", e)

        # ---- Add Address (Bottom Center) ----
        if business_address:
            font = ImageFont.load_default()
            text_w, text_h = draw.textsize(business_address, font=font)

            draw.text(
                ((base_image.width - text_w) / 2, base_image.height - text_h - 25),
                business_address,
                fill=(255, 255, 255),
                font=font
            )

        base_image.save(output_file)
        print("✅ Added business branding (logo + address).")

    except Exception as e:
        print("⚠️ Branding overlay failed:", e)

    return output_file


def add_footer(base_file_path, logo_url=None, business_address=""):
    """
    Adds a footer bar with:
    - Logo on bottom-left
    - Address centered at bottom
    """
    try:
        base_image = Image.open(base_file_path).convert("RGBA")
        draw = ImageDraw.Draw(base_image)
        padding = 20
        footer_height = 120  # Height of footer bar

        # Draw semi-transparent black footer
        footer_bar = Image.new("RGBA", (base_image.width, footer_height), (0, 0, 0, 150))
        base_image.paste(footer_bar, (0, base_image.height - footer_height), footer_bar)

        # ---- Add Logo (Bottom-Left in Footer) ----
        if logo_url:
            try:
                if logo_url.startswith("http"):
                    response = requests.get(logo_url)
                    logo_img = Image.open(BytesIO(response.content)).convert("RGBA")
                else:
                    logo_img = Image.open(logo_url).convert("RGBA")

                max_width = 160
                ratio = max_width / logo_img.width
                logo_img = logo_img.resize((max_width, int(logo_img.height * ratio)))

                x_pos = padding
                y_pos = base_image.height - footer_height + (footer_height - logo_img.height)//2
                base_image.paste(logo_img, (x_pos, y_pos), logo_img)
            except Exception as e:
                print("⚠️ Failed to add logo in footer:", e)

        # ---- Add Address (Center) ----
        if business_address:
            try:
                # Use default font
                font = ImageFont.load_default(40)

                # text_w, text_h = draw.text(text=business_address, font=font)
                x_center = (base_image.width - 500) // 2
                y_center = base_image.height - footer_height + (footer_height - 100) // 2
                draw.text(xy=(x_center, y_center), text=business_address, font=font, fill=(255, 255, 255))
                # draw.text((x_center, y_center), business_address, fill=(255, 255, 255), font=font)
            except Exception as e:
                print("⚠️ Failed to add address text:", e)

        base_image.save(base_file_path)
        print(f"✅ Footer added successfully to '{base_file_path}'.")

    except Exception as e:
        print("⚠️ Failed to add footer:", e)
