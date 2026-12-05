from PIL import Image
from rest_framework import serializers
from .models import Story, PostShare


MAX_STORY_IMAGE_SIZE = 5 * 1024 * 1024



ALLOWED_IMAGE_FORMATS = ["JPEG", "PNG"]


class StorySerializer(serializers.ModelSerializer):

    author_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Story
        fields = ["id", "author_id", "image", "created_at", "expires_at"]
        read_only_fields = ["id", "author_id", "created_at", "expires_at"]

    def validate_image(self, image_file):

        if image_file.size > MAX_STORY_IMAGE_SIZE:
            raise serializers.ValidationError("Расм аз 5 MB зиёд аст.")

        try:
            image_file.seek(0)

            img = Image.open(image_file)
            img.verify()

            image_format = img.format

        except Exception:
            raise serializers.ValidationError("Расм нодуруст аст.")

        finally:
            image_file.seek(0)

        if image_format not in ALLOWED_IMAGE_FORMATS:
            raise serializers.ValidationError("Танҳо JPEG ва PNG иҷозат аст.")

        return image_file


class PostShareSerializer(serializers.ModelSerializer):

    shared_by_id = serializers.IntegerField(read_only=True)
    post_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = PostShare
        fields = ["id", "shared_by_id", "post_id", "created_at"]
        read_only_fields = ["id", "shared_by_id", "post_id", "created_at"]