from django.db import models
from django.conf import settings
from django.utils.text import slugify


class Genre(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(unique=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Language(models.Model):
    name = models.CharField(max_length=50, unique=True)
    code = models.CharField(max_length=10, unique=True)

    def __str__(self):
        return self.name


class CastMember(models.Model):
    name = models.CharField(max_length=100)
    role = models.CharField(max_length=50, blank=True)
    image = models.ImageField(upload_to='cast/', blank=True, null=True)

    def __str__(self):
        return self.name


class Movie(models.Model):
    STATUS_CHOICES = [
        ('now_showing', 'Now Showing'),
        ('coming_soon', 'Coming Soon'),
        ('ended', 'Ended'),
    ]

    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField()
    duration = models.PositiveIntegerField(help_text="Duration in minutes")
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=0.0)
    release_date = models.DateField()
    poster = models.ImageField(upload_to='movies/posters/', blank=True, null=True)
    trailer_url = models.URLField(blank=True, null=True)
    cast = models.ManyToManyField(CastMember, related_name='movies', blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='coming_soon')
    city = models.CharField(max_length=100, default='Mumbai')
    min_price = models.DecimalField(max_digits=10, decimal_places=2, default=200.00)
    is_active = models.BooleanField(default=True)
    genres = models.ManyToManyField(Genre, related_name='movies')
    languages = models.ManyToManyField(Language, related_name='movies')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def get_youtube_embed_url(self):
        """Convert YouTube URL to embed URL"""
        if not self.trailer_url:
            return None
        import re
        patterns = [
            r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com\/watch\?.*v=([a-zA-Z0-9_-]{11})',
        ]
        for pattern in patterns:
            match = re.search(pattern, self.trailer_url)
            if match:
                return f"https://www.youtube.com/embed/{match.group(1)}"
        return None

    def get_youtube_video_id(self):
        """Extract just the video ID"""
        embed_url = self.get_youtube_embed_url()
        if embed_url:
            return embed_url.split('/')[-1]
        return None

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class Review(models.Model):
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.PositiveIntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField()
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['movie', 'user']

    def __str__(self):
        return f"{self.user.email} - {self.movie.title} - {self.rating}★"