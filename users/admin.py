from django.contrib import admin
from .models import UserProfile, Follow, Block, Report

admin.site.register(UserProfile)
admin.site.register(Follow)
admin.site.register(Block)
admin.site.register(Report)