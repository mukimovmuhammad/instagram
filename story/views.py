from django.apps import apps
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from .models import Story, PostShare
from .serializers import *


def is_blocked(user1, user2):
    if user1.id == user2.id:
        return False

    Block = apps.get_model("blocks", "Block")

    return (
        Block.objects.filter(blocker=user1, blocked=user2).exists()
        or Block.objects.filter(blocker=user2, blocked=user1).exists())

def can_view_post(user, post):
    if is_blocked(user, post.author):
        return False

    if hasattr(post, "is_visible_to"):
        return post.is_visible_to(user)

    return True



def active_stories_queryset(user=None):
    stories = Story.objects.filter(expires_at__gt=timezone.now()).order_by("-created_at")

    if user and user.is_authenticated:
        Block = apps.get_model("blocks", "Block")

        blocked_ids = Block.objects.filter(blocker=user).values_list("blocked_id", flat=True)

        blocked_by_ids = Block.objects.filter(blocked=user).values_list("blocker_id", flat=True)

        stories = stories.exclude(author_id__in=blocked_ids)
        stories = stories.exclude(author_id__in=blocked_by_ids)

    return stories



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

        return Response({"data": self.get_serializer(story).data},status=status.HTTP_201_CREATED)


class StoryDetailDeleteView(generics.RetrieveDestroyAPIView):
    serializer_class = StorySerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_url_kwarg = "story_id"

    def get_queryset(self):
        return active_stories_queryset(self.request.user)

    def retrieve(self, request, *args, **kwargs):
        story = self.get_object()

        return Response({"data": self.get_serializer(story).data},status=status.HTTP_200_OK)

    def perform_destroy(self, instance):
        if instance.author_id != self.request.user.id:
            raise PermissionDenied("Танҳо муаллифи Story метавонад онро нест кунад.")

        instance.delete()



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

        if not can_view_post(request.user, post):
            raise PermissionDenied("Шумо ҳуқуқи Share кардани ин постро надоред.")

        share, created = PostShare.objects.get_or_create(shared_by=request.user,post=post)

        data = self.get_serializer(share).data

        if created:
            return Response({"data": data},status=status.HTTP_201_CREATED)

        return Response({"data": data},status=status.HTTP_200_OK)



class ShareListView(generics.ListAPIView):
    serializer_class = PostShareSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        shares = PostShare.objects.all().order_by("-created_at")

        return [
            share for share in shares
            if can_view_post(self.request.user, share.post)
        ]