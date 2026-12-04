from django.urls import path
from .views import HashtagListCreateView, PostHashtagsUpdateView

urlpatterns = [
    path("hashtags/", HashtagListCreateView.as_view(), name="hashtag-list-create"),
    path("posts/<int:post_id>/hashtags/", PostHashtagsUpdateView.as_view(), name="post-hashtags-update"),
]