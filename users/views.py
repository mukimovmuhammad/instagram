from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Q
from accounts.models import CustomUser
from .serializers import UserSerializer, UserProfileSerializer, FollowSerializer, BlockSerializer,ReportSerializer
from .models import Block, UserProfile, Follow,Report
from .pagination import UserPagination
from drf_spectacular.utils import extend_schema
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
class UserListView(APIView):
    @extend_schema(responses=UserSerializer(many=True))
    def get(self, request):
        user = request.user
        blocked_users = Block.objects.filter(Q(blocker=user) | Q(blocked=user))
        hidden_ids = []
        for block in blocked_users:
            if block.blocker == user:
                hidden_ids.append(block.blocked_id)
            else:
                hidden_ids.append(block.blocker_id)

        queryset = CustomUser.objects.exclude(id=user.id).exclude(id__in=hidden_ids)
        search = request.query_params.get('search')
        if search:
            queryset = queryset.filter(username__icontains=search)
        queryset = queryset.order_by('id')
        paginator = UserPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = UserSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class UserDetailView(APIView):
    @extend_schema(responses=UserSerializer)
    def get(self, request, user_id):
        user = request.user
        blocked_users = Block.objects.filter(Q(blocker=user) | Q(blocked=user))
        hidden_ids = []
        for block in blocked_users:
            if block.blocker == user:
                hidden_ids.append(block.blocked_id)
            else:
                hidden_ids.append(block.blocker_id)

        queryset = CustomUser.objects.exclude(id=user.id).exclude(id__in=hidden_ids)
        target = queryset.filter(id=user_id).first()

        if not target:
            return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = UserSerializer(target)
        return Response(serializer.data)


class UserProfileView(APIView):
    @extend_schema(responses=UserProfileSerializer)
    def get(self, request, user_id):
        user = request.user
        blocked_users = Block.objects.filter(Q(blocker=user) | Q(blocked=user))
        hidden_ids = []
        for block in blocked_users:
            if block.blocker == user:
                hidden_ids.append(block.blocked_id)
            else:
                hidden_ids.append(block.blocker_id)
        queryset = UserProfile.objects.exclude(user_id__in=hidden_ids)
        profile = queryset.filter(user_id=user_id).first()
        if not profile:
            return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        serializer = UserProfileSerializer(profile)
        return Response(serializer.data)


class MyProfileView(APIView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    @extend_schema(responses=UserProfileSerializer)
    def get(self, request):
        profile, created = UserProfile.objects.get_or_create(user=request.user)
        serializer = UserProfileSerializer(profile)
        return Response(serializer.data)

    @extend_schema(request={'multipart/form-data': UserProfileSerializer},responses=UserProfileSerializer)
    def patch(self, request):
        profile, created = UserProfile.objects.get_or_create(user=request.user)
        serializer = UserProfileSerializer(profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class FollowView(APIView):
    @extend_schema(request=FollowSerializer, responses=FollowSerializer)
    def post(self, request):
        serializer = FollowSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(follower=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class UnfollowView(APIView):
    @extend_schema(responses=None)
    def delete(self, request, user_id):
        follow = Follow.objects.filter(follower=request.user,following_id=user_id).first()
        if not follow:
            return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        follow.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class FollowersView(APIView):
    @extend_schema(responses=UserSerializer(many=True))
    def get(self, request, user_id):
        user = request.user
        blocked_users = Block.objects.filter(Q(blocker=user) | Q(blocked=user))
        hidden_ids = []
        for block in blocked_users:
            hidden_ids.append(block.blocker_id)
            hidden_ids.append(block.blocked_id)

        followers = Follow.objects.filter(following_id=user_id)
        queryset = CustomUser.objects.filter(id__in=followers.values_list('follower_id', flat=True)).exclude(id__in=hidden_ids)
        paginator = UserPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = UserSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class FollowingView(APIView):
    @extend_schema(responses=UserSerializer(many=True))
    def get(self, request, user_id):
        user = request.user
        blocked_users = Block.objects.filter(Q(blocker=user) | Q(blocked=user))
        hidden_ids = []
        for block in blocked_users:
            hidden_ids.append(block.blocker_id)
            hidden_ids.append(block.blocked_id)

        following = Follow.objects.filter(follower_id=user_id)
        queryset = CustomUser.objects.filter(id__in=following.values_list('following_id', flat=True)).exclude(id__in=hidden_ids)
        paginator = UserPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = UserSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class BlockView(APIView):
    @extend_schema(request=BlockSerializer, responses=BlockSerializer)
    def post(self, request):
        serializer = BlockSerializer(data=request.data)
        if serializer.is_valid():
            blocked = serializer.validated_data['blocked']
            if blocked == request.user:
                return Response({'message': 'You cannot block yourself'},status=status.HTTP_400_BAD_REQUEST)
            Follow.objects.filter(Q(follower=request.user, following=blocked) |Q(follower=blocked, following=request.user)).delete()
            serializer.save(blocker=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class UnblockView(APIView):
    @extend_schema(responses=None)
    def delete(self, request, user_id):
        block = Block.objects.filter(blocker=request.user,blocked_id=user_id).first()
        if not block:
            return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        block.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class BlockedUsersView(APIView):
    @extend_schema(responses=BlockSerializer(many=True))
    def get(self, request):
        queryset = Block.objects.filter(blocker=request.user).order_by('-created_at')
        paginator = UserPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = BlockSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class ReportView(APIView):
    @extend_schema(request=ReportSerializer, responses=ReportSerializer)
    def post(self, request, user_id):
        reported_user = CustomUser.objects.filter(id=user_id).first()
        if not reported_user:
            return Response({'detail': 'User not found.'},status=status.HTTP_404_NOT_FOUND)
        if reported_user == request.user:
            return Response({'message': 'You cannot report yourself.'},status=status.HTTP_400_BAD_REQUEST)

        serializer = ReportSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(reporter=request.user,reported_user=reported_user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class MyReportsView(APIView):
    @extend_schema(responses=ReportSerializer(many=True))
    def get(self, request):
        queryset = Report.objects.filter(reporter=request.user).order_by('-created_at')
        paginator = UserPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = ReportSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)