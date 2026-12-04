from django.db import transaction
from django.db.models.signals import m2m_changed, post_delete
from django.dispatch import receiver
from django.utils import timezone

from .models import Post, PostImage


@receiver(m2m_changed, sender=Post.hashtags.through)
def update_post_timestamp_for_tags(sender, instance, action, reverse, pk_set, using, **kwargs):
    posts = Post.objects.using(using)
    if action == "post_add" and pk_set:
        ids = pk_set if reverse else [instance.pk]
        posts.filter(pk__in=ids).update(updated_at=timezone.now())
    elif action in {"pre_remove", "pre_clear"}:
        if reverse:
            affected = posts.filter(hashtags=instance)
            if action == "pre_remove":
                affected = affected.filter(pk__in=pk_set)
        else:
            tags = instance.hashtags.using(using)
            if action == "pre_remove":
                tags = tags.filter(pk__in=pk_set)
            affected = posts.filter(pk=instance.pk, hashtags__in=tags)
        affected.update(updated_at=timezone.now())


@receiver(post_delete, sender=PostImage)
def delete_post_image_file(sender, instance, using, **kwargs):
    if instance.image:
        storage = instance.image.storage
        name = instance.image.name
        transaction.on_commit(lambda: storage.delete(name), using=using, robust=True)
