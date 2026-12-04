from django.contrib.auth import get_user_model

from users.services import blocked_user_ids

from .models import Comment, Post


def visible_users(viewer_id):
    return get_user_model().objects.exclude(pk__in=blocked_user_ids(viewer_id))


def visible_posts(viewer_id):
    return Post.objects.exclude(author_id__in=blocked_user_ids(viewer_id))


def visible_comments(post, viewer_id):
    return (
        Comment.objects.filter(post=post)
        .exclude(author_id__in=blocked_user_ids(viewer_id))
        .exclude(author_id__in=blocked_user_ids(post.author_id))
    )
