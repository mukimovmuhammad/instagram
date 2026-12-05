from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q
from accounts.models import CustomUser
from posts.models import Post
from hashtags.models import Hashtag
from users.models import Block                 
from .serializers import *


class SearchView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        query = request.query_params.get('q', '').strip()
        if not query:
            return Response({'message': 'Search query is required'},status=status.HTTP_400_BAD_REQUEST)
        user = request.user
        blocked_users = Block.objects.filter(Q(blocker=user) | Q(blocked=user))
        hidden_ids = []
        for block in blocked_users:
            if block.blocker_id == user.id:
                hidden_ids.append(block.blocked_id)
            else:
                hidden_ids.append(block.blocker_id)
        users = CustomUser.objects.exclude(id=user.id).exclude(id__in=hidden_ids).filter(Q(username__icontains=query) |Q(first_name__icontains=query) |Q(last_name__icontains=query)).order_by('id')[:10]
        posts = Post.objects.exclude(author_id__in=hidden_ids).filter(Q(caption__icontains=query)).order_by('-created_at')[:10]
        hashtags = Hashtag.objects.filter(name__icontains=query).order_by('id')[:10]
        return Response({
            'users': SearchUserSerializer(users, many=True).data,
            'posts': SearchPostSerializer(posts, many=True).data,
            'hashtags': SearchHashtagSerializer(hashtags, many=True).data
        })