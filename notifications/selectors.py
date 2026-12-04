from django.db.models import Exists, OuterRef, Q

from posts.selectors import visible_posts
from users.services import blocked_user_ids

from .models import Notification


def visible_notifications(user_id):
    post_kinds = ("like", "comment")
    visible_target = visible_posts(user_id).filter(pk=OuterRef("target_id"))
    visible_post_notice = ~Q(actor_id__in=blocked_user_ids(user_id)) & Q(Exists(visible_target))
    return Notification.objects.filter(recipient_id=user_id).filter(
        ~Q(kind__in=post_kinds) | visible_post_notice
    )
