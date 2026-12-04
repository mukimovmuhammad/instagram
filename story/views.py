from django.apps import apps
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from .models import PostShare, Story
from .serializers import PostShareSerializer, StorySerializer


def _is_blocked(user_a, user_b) -> bool:
    """
    Ин функсияро ба модели воқеии блок-и Кавсар пайваст кун.
    Агар блок бошад -> True, вагарна -> False.
    """
    if not user_a or not user_b or user_a.id == user_b.id:
        return False
    # Намуна:
    # Block = apps.get_model("blocks", "Block")
    # return Block.objects.filter(
    #     blocker=user_a, blocked=user_b
    # ).exists() or Block.objects.filter(
    #     blocker=user_b, blocked=user_a
    # ).exists()
    return False


def _can_view_post(user, post) -> bool:
    """
    Қоидаи намоён будани Post (Муҳаммад) + санҷиши блок (Кавсар).
    """
    if _is_blocked(user, getattr(post, "author", None)):
        return False

    # Агар дар Post метод ё майдони намоён будан бошад, инҷо татбиқ мешавад:
    # Намуна:
    # if hasattr(post, "is_visible_to"):
    #     return post.is_visible_to(user)
    return True


def active_stories_queryset(user=None):
    qs = Story.objects.filter(expires_at__gt=timezone.now()).order_by("-created_at", "-id")
    if user is not None and user.is_authenticated:
        # Агар модели блок мавҷуд бошад, ID-ҳои блокшударо дар сатҳи DB истисно кун (exclude(author_id__in=...))
        blocked_ids = [
            uid for uid in qs.values_list("author_id", flat=True).distinct()
            if _is_blocked(user, type("U", (), {"id": uid})())
        ]
        if blocked_ids:
            qs = qs.exclude(author_id__in=blocked_ids)
    return qs


class StoryListCreateView(generics.ListCreateAPIView):
    serializer_class = StorySerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return active_stories_queryset(self.request.user)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        story = serializer.save(author=request.user)
        data = self.get_serializer(story).data
        return Response({"data": data}, status=status.HTTP_201_CREATED)


class StoryDetailDeleteView(generics.RetrieveDestroyAPIView):
    serializer_class = StorySerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_url_kwarg = "story_id"

    def get_queryset(self):
        return active_stories_queryset(self.request.user)

    def retrieve(self, request, *args, **kwargs):
        story = self.get_object()
        data = self.get_serializer(story).data
        return Response({"data": data}, status=status.HTTP_200_OK)

    def perform_destroy(self, instance):
        if instance.author_id != self.request.user.id:
            raise PermissionDenied("Танҳо муаллифи стори метавонад онро нест кунад.")
        instance.delete()

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)


class UserStoryListView(generics.ListAPIView):
    serializer_class = StorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user_id = self.kwargs["user_id"]
        return active_stories_queryset(self.request.user).filter(author_id=user_id)


class PostShareCreateView(generics.CreateAPIView):
    serializer_class = PostShareSerializer
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request, *args, **kwargs):
        Post = apps.get_model("posts", "Post")
        post = get_object_or_404(Post, id=kwargs["post_id"])

        if not _can_view_post(request.user, post):
            raise PermissionDenied("Шумо ҳуқуқи мубодилаи ин постро надоред.")

        share, created = PostShare.objects.get_or_create(
            shared_by=request.user,
            post=post,
        )
        data = self.get_serializer(share).data
        code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response({"data": data}, status=code)


class ShareListView(generics.ListAPIView):
    serializer_class = PostShareSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = PostShare.objects.select_related("post", "post__author").order_by("-created_at", "-id")
        return [share for share in qs if _can_view_post(self.request.user, share.post)]