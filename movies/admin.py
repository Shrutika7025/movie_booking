from django.contrib import admin
from .models import Genre, Language, CastMember, Movie, Review


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Language)
class LanguageAdmin(admin.ModelAdmin):
    list_display = ['name', 'code']


@admin.register(CastMember)
class CastMemberAdmin(admin.ModelAdmin):
    list_display = ['name', 'role']


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ['title', 'status', 'rating', 'release_date', 'city', 'min_price', 'is_active']
    list_filter = ['status', 'genres', 'languages', 'is_active', 'city']
    search_fields = ['title', 'description']
    prepopulated_fields = {'slug': ('title',)}
    filter_horizontal = ['genres', 'languages', 'cast']
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('title', 'slug', 'description', 'duration', 'rating', 'release_date', 'status', 'is_active')
        }),
        ('Media', {
            'fields': ('poster', 'trailer_url'),
        }),
        ('Classification', {
            'fields': ('genres', 'languages', 'cast', 'city')
        }),
        ('Pricing', {
            'fields': ('min_price',),
        }),
    )


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['movie', 'user', 'rating', 'created_at']
    list_filter = ['rating', 'created_at']