from django.urls import path
from .views import *

urlpatterns = [
    path('users/', UserListView.as_view(), name='user-list'),
    path('users/<int:user_id>/', UserDetailView.as_view(), name='user-detail'),
    path('users/<int:user_id>/profile/', UserProfileView.as_view(), name='user-profile'),

    path('profiles/me/', MyProfileView.as_view(), name='my-profile'),

    path('users/follow/', FollowView.as_view(), name='follow'),
    path('users/<int:user_id>/unfollow/', UnfollowView.as_view(), name='unfollow'),

    path('users/<int:user_id>/followers/', FollowersView.as_view(), name='followers'),
    path('users/<int:user_id>/following/', FollowingView.as_view(), name='following'),

    path('users/block/', BlockView.as_view(), name='block'),
    path('users/<int:user_id>/unblock/', UnblockView.as_view(), name='unblock'),
    path('users/blocked/', BlockedUsersView.as_view(), name='blocked-users'),

    path('users/<int:user_id>/report/', ReportView.as_view(), name='report-user'),
    path('reports/me/', MyReportsView.as_view(), name='my-reports'),
]
