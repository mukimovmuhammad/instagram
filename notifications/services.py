from .models import Notification


def create_notification(recipient, actor, kind, target_id):
    if recipient == actor:
        return

    return Notification.objects.create(recipient=recipient,actor=actor,kind=kind,target_id=target_id)
