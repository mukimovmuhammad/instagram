from django.urls import path

from . import views


app_name = "posts"

urlpatterns = [
    path("posts/", views.PostListView.as_view(), name="list"),
    path("users/<int:user_id>/posts/", views.UserPostListView.as_view(), name="user-list"),
    path("posts/<int:post_id>/", views.PostDetailView.as_view(), name="detail"),
    path("posts/<int:post_id>/images/", views.PostImageView.as_view(), name="images"),
    path("posts/<int:post_id>/images/<int:image_id>/", views.PostImageMediaView.as_view(), name="media"),
    path("posts/<int:post_id>/like/", views.PostLikeView.as_view(), name="like"),
    path("posts/<int:post_id>/comments/", views.PostCommentsView.as_view(), name="comments"),
    path(
        "posts/<int:post_id>/comments/<int:comment_id>/",
        views.CommentDetailView.as_view(),
        name="comment-detail",
    ),
]
