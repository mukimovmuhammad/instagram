from django.db.models.signals import post_save
from django.dispatch import receiver
from chat.models import Message
from .services import create_notification


@receiver(post_save, sender=Message)
def message_notification(sender, instance, created, **kwargs):
    if created:
        chat = instance.chat

        if instance.sender == chat.user_one:
            recipient = chat.user_two

        elif instance.sender == chat.user_two:
            recipient = chat.user_one

        else:
            return

        create_notification(recipient=recipient,actor=instance.sender,kind="message",target_id=chat.id)