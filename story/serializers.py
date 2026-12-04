from PIL import Image
from rest_framework import serializers
from .models import *

MAX_STORY_IMAGE_SIZE = 5 * 1024 * 1024
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG"}


class StorySerializer(serializers.ModelSerializer):
    author_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Story
        fields = ["id", "author_id", "image", "created_at", "expires_at"]
        read_only_fields = ["id", "author_id", "created_at", "expires_at"]

    def validate_image(self, image_file):
        if image_file.size > MAX_STORY_IMAGE_SIZE:
            raise serializers.ValidationError("Ҳаҷми тасвир набояд аз 5 MB зиёд бошад.")

        try:
            image_file.seek(0)
            with Image.open(image_file) as img:
                img.verify()
                img_format = (img.format or "").upper()
        except Exception:
            raise serializers.ValidationError("Файли тасвир нодуруст аст.")
        finally:
            image_file.seek(0)

        if img_format not in ALLOWED_IMAGE_FORMATS:
            raise serializers.ValidationError("Танҳо тасвири JPEG ё PNG иҷозат дода мешавад.")

        return image_file

class PostShareSerializer(serializers.ModelSerializer):
    shared_by_id = serializers.IntegerField(read_only=True)
    post_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = PostShare
        fields = ["id", "shared_by_id", "post_id", "created_at"]
        read_only_fields = ["id", "shared_by_id", "post_id", "created_at"]    