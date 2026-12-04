from django.urls import path
from .views import *

urlpatterns = [
    path("stories/", StoryListCreateView.as_view(), name="story-list-create"),
    path("stories/<int:story_id>/", StoryDetailDeleteView.as_view(), name="story-detail-delete"),
    path("users/<int:user_id>/stories/", UserStoryListView.as_view(), name="user-story-list"),
    path("posts/<int:post_id>/shares/", PostShareCreateView.as_view(), name="post-share-create"),
    path("shares/", ShareListView.as_view(), name="share-list"),
]