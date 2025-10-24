import cloudinary
import cloudinary.uploader
import os
from dotenv import load_dotenv

load_dotenv()
cloudinary.config(
    cloud_name="dmzm7wpfu",
    api_key="656485769755721",
    api_secret=os.getenv("CLOUDINARY_KEY"),  # Click 'View API Keys' above to copy your API secret
    secure=True
)


def upload_image(image_path,public_id):
    upload_result = cloudinary.uploader.upload(image_path,
                                               public_id=public_id)
    return upload_result["secure_url"]
