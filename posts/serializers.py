from datetime import timezone

from PIL import Image
from rest_framework import serializers
from rest_framework.reverse import reverse

from .models import Comment, Post, PostImage, PostLike


class PostImageUploadField(serializers.ImageField):
    def to_internal_value(self, data):
        if getattr(data, "size", 0) > 5 * 1024 * 1024:
            raise serializers.ValidationError("The image must be at most 5 MB.")
        upload = super().to_internal_value(data)
        if upload.image.format not in {"JPEG", "PNG"}:
            raise serializers.ValidationError("Upload a JPEG or PNG image.")
        try:
            with Image.open(upload) as image:
                image.load()
        except (OSError, ValueError, SyntaxError):
            raise serializers.ValidationError("Upload a valid JPEG or PNG image.")
        finally:
            upload.seek(0)
        return upload


class ImageUploadSerializer(serializers.Serializer):
    image = PostImageUploadField()


class PostCreateSerializer(serializers.Serializer):
    caption = serializers.CharField(required=False, allow_blank=True)
    image = PostImageUploadField(required=False)

    def validate(self, attrs):
        if not attrs.get("caption") and "image" not in attrs:
            raise serializers.ValidationError("Provide a nonblank caption or an image.")
        return attrs


class CaptionSerializer(serializers.Serializer):
    caption = serializers.CharField(allow_blank=True)

    def validate_caption(self, caption):
        if not caption and not self.instance.images.exists():
            raise serializers.ValidationError("A post without images needs a nonblank caption.")
        return caption


class ImageLinkField(serializers.URLField):
    def to_representation(self, image):
        return reverse(
            "posts:media",
            kwargs={"post_id": image.post_id, "image_id": image.pk},
            request=self.context.get("request"),
        )


class ImageSummarySerializer(serializers.ModelSerializer):
    image = ImageLinkField(source="*", read_only=True)

    class Meta:
        model = PostImage
        fields = ("id", "image")


class ImageSerializer(ImageSummarySerializer):
    post_id = serializers.IntegerField(read_only=True)
    created_at = serializers.DateTimeField(default_timezone=timezone.utc, read_only=True)

    class Meta(ImageSummarySerializer.Meta):
        fields = ("id", "post_id", "image", "created_at")


class HashtagSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class PostSerializer(serializers.ModelSerializer):
    author_id = serializers.IntegerField(read_only=True)
    images = ImageSummarySerializer(many=True)
    hashtags = HashtagSerializer(many=True)
    created_at = serializers.DateTimeField(default_timezone=timezone.utc, read_only=True)
    updated_at = serializers.DateTimeField(default_timezone=timezone.utc, read_only=True)

    class Meta:
        model = Post
        fields = ("id", "author_id", "caption", "images", "hashtags", "created_at", "updated_at")


class LikeSerializer(serializers.ModelSerializer):
    post_id = serializers.IntegerField(read_only=True)
    user_id = serializers.IntegerField(read_only=True)
    created_at = serializers.DateTimeField(default_timezone=timezone.utc, read_only=True)

    class Meta:
        model = PostLike
        fields = ("id", "post_id", "user_id", "created_at")


class CommentCreateSerializer(serializers.Serializer):
    text = serializers.CharField()


class CommentSerializer(serializers.ModelSerializer):
    post_id = serializers.IntegerField(read_only=True)
    author_id = serializers.IntegerField(read_only=True)
    created_at = serializers.DateTimeField(default_timezone=timezone.utc, read_only=True)

    class Meta:
        model = Comment
        fields = ("id", "post_id", "author_id", "text", "created_at")
