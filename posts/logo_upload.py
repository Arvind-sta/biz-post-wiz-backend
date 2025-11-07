import cloudinary.uploader

def upload_logo(file):
    response = cloudinary.uploader.upload(
        file,
        folder="user_logos",
        resource_type="image"
    )
    return response.get("secure_url")
