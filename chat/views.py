from django.db.models import Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from drf_spectacular.utils import extend_schema
from .models import Chat
from .serializers import ChatSerializer, CreateChatSerializer
from django.shortcuts import get_object_or_404
from .models import Message
from .serializers import MessageSerializer
from rest_framework.generics import RetrieveUpdateDestroyAPIView,DestroyAPIView,ListCreateAPIView
from .serializers import EditMessageSerializer


class ChatView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=ChatSerializer(many=True))
    def get(self, request):
        chats = Chat.objects.filter( Q(user_one=request.user) | Q(user_two=request.user))

        serializer = ChatSerializer(chats, many=True)
        return Response(serializer.data)

    @extend_schema(request=CreateChatSerializer, responses=ChatSerializer)
    def post(self, request):
        serializer = CreateChatSerializer(data=request.data,context={"request": request})
        serializer.is_valid(raise_exception=True)

        user_id = request.user.id
        other_id = serializer.validated_data["user_id"]

        chat, created = Chat.objects.get_or_create( user_one_id=min(user_id, other_id),user_two_id=max(user_id, other_id))

        serializer = ChatSerializer(chat)

        if created:
            return Response(serializer.data,status=status.HTTP_201_CREATED)

        return Response(serializer.data)


class MessageView(ListCreateAPIView):
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]

    def get_chat(self):
        return get_object_or_404(
            Chat.objects.filter(Q(user_one=self.request.user) |Q(user_two=self.request.user)),id=self.kwargs['chat_id'])

    def get_queryset(self):
        return Message.objects.filter(chat=self.get_chat()).order_by('-created_at', '-id')

    def perform_create(self, serializer):
        serializer.save(sender=self.request.user,chat=self.get_chat())

class MessageDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = EditMessageSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Message.objects.filter(Q(chat__user_one=self.request.user) |Q(chat__user_two=self.request.user),sender=self.request.user,chat_id=self.kwargs['chat_id'])


class DeleteChatView(DestroyAPIView):
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Chat.objects.filter(Q(user_one=self.request.user) |Q(user_two=self.request.user))