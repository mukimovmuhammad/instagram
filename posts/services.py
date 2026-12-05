from uuid import uuid4

from django.utils import timezone
from notifications.services import create_notification

from .models import Comment, Post, PostImage, PostLike


def touch_post(post):
    post.updated_at = timezone.now()
    post.save(update_fields=("updated_at",))


def add_image(post, upload):
    extension = {"JPEG": "jpg", "PNG": "png"}[upload.image.format]
    upload.name = f"{uuid4().hex}.{extension}"
    image = PostImage.objects.create(post=post, image=upload)
    touch_post(post)
    return image


def create_post(author, caption="", image=None):
    post = Post.objects.create(author=author, caption=caption)
    if image is not None:
        add_image(post, image)
    return post


def like_post(post, user):
    like, created = PostLike.objects.get_or_create(post=post, user=user)
    if created and post.author_id != user.pk:
        create_notification(post.author, user, "like", post.pk)
    return like, created


def add_comment(post, author, text):
    comment = Comment.objects.create(post=post, author=author, text=text)
    if post.author_id != author.pk:
        create_notification(post.author, author, "comment", post.pk)
    return comment
