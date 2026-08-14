from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, UserProfile, RecentlyViewed


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ['email', 'username', 'phone', 'is_admin', 'is_staff', 'created_at']
    list_filter = ['is_admin', 'is_staff', 'created_at']
    search_fields = ['email', 'username', 'phone']
    ordering = ['-created_at']
    fieldsets = UserAdmin.fieldsets + (
        ('Extra Info', {'fields': ('phone', 'is_admin')}),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'city', 'country']
    search_fields = ['user__email', 'city']


@admin.register(RecentlyViewed)
class RecentlyViewedAdmin(admin.ModelAdmin):
    list_display = ['user', 'movie_title', 'viewed_at']
    list_filter = ['viewed_at']