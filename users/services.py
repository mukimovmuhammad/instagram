from django.db.models import Case, F, Q, When

from .models import Block, UserProfile


def blocked_user_ids(user_id):
    return (
        Block.objects.filter(Q(blocker_id=user_id) | Q(blocked_id=user_id))
        .annotate(other_user=Case(When(blocker_id=user_id, then=F("blocked_id")), default=F("blocker_id")))
        .values("other_user")
    )

def create_user_profile(user):
    profile, created = UserProfile.objects.get_or_create(user=user)
    return profile
