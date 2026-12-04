from django.urls import path
from .views import *

urlpatterns = [
    path("", ChatView.as_view(), name="chats"),
    path('<int:chat_id>/messages/', MessageView.as_view()),
    path('<int:chat_id>/messages/<int:pk>/',MessageDetailView.as_view()),
    path('<int:pk>/', DeleteChatView.as_view()),
]