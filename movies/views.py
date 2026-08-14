from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q, Avg, Count
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from .models import Movie, Genre, Language
from .forms import ReviewForm
from django.core.paginator import Paginator
from bookings.models import Booking


def home(request):
    trending_movies = Movie.objects.filter(status='now_showing').order_by('-rating')[:6]
    now_showing = Movie.objects.filter(status='now_showing')[:8]
    coming_soon = Movie.objects.filter(status='coming_soon')[:4]
    
    context = {
        'trending_movies': trending_movies,
        'now_showing': now_showing,
        'coming_soon': coming_soon,
    }
    return render(request, 'movies/home.html', context)


def movie_list(request):
    movies = Movie.objects.all()
    genres = Genre.objects.all()
    languages = Language.objects.all()
    
    search_query = request.GET.get('search', '')
    if search_query:
        movies = movies.filter(Q(title__icontains=search_query) | Q(description__icontains=search_query))
    
    genre_filter = request.GET.get('genre', '')
    if genre_filter:
        movies = movies.filter(genres__slug=genre_filter)
    
    lang_filter = request.GET.get('language', '')
    if lang_filter:
        movies = movies.filter(languages__code=lang_filter)
    
    status_filter = request.GET.get('status', '')
    if status_filter:
        movies = movies.filter(status=status_filter)
    
    sort_by = request.GET.get('sort', '')
    if sort_by == 'rating':
        movies = movies.order_by('-rating')
    elif sort_by == 'newest':
        movies = movies.order_by('-release_date')
    elif sort_by == 'oldest':
        movies = movies.order_by('release_date')
    
    context = {
        'movies': movies,
        'genres': genres,
        'languages': languages,
        'search_query': search_query,
        'genre_filter': genre_filter,
        'lang_filter': lang_filter,
        'status_filter': status_filter,
        'sort_by': sort_by,
    }
    return render(request, 'movies/movie_list.html', context)


def movie_detail(request, slug):
    movie = get_object_or_404(Movie, slug=slug)
    reviews = movie.reviews.all().order_by('-created_at')
    avg_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or 0
    
    # Similar movies (same genre, exclude current)
    similar_movies = Movie.objects.filter(
        genres__in=movie.genres.all(),
        is_active=True
    ).exclude(id=movie.id).distinct()[:4]
    
    # Check if user can review (has confirmed booking)
    can_review = False
    user_review = None
    if request.user.is_authenticated:
        can_review = Booking.objects.filter(
            user=request.user,
            show__movie=movie,
            status='confirmed'
        ).exists()
        user_review = reviews.filter(user=request.user).first()
    
    context = {
        'movie': movie,
        'reviews': reviews,
        'avg_rating': round(avg_rating, 1),
        'similar_movies': similar_movies,
        'can_review': can_review,
        'user_review': user_review,
    }
    return render(request, 'movies/movie_detail.html', context)


@login_required
def add_review(request, slug):
    movie = get_object_or_404(Movie, slug=slug)
    
    # Must have confirmed booking
    has_booked = Booking.objects.filter(
        user=request.user,
        show__movie=movie,
        status='confirmed'
    ).exists()
    
    if not has_booked:
        messages.error(request, 'You can only review movies you have watched.')
        return redirect('movie_detail', slug=slug)
    
    # Get existing review if any
    existing = movie.reviews.filter(user=request.user).first()
    
    if request.method == 'POST':
        form = ReviewForm(request.POST, instance=existing)
        if form.is_valid():
            review = form.save(commit=False)
            review.movie = movie
            review.user = request.user
            review.is_verified = True
            review.save()
            messages.success(request, 'Review submitted!')
            return redirect('movie_detail', slug=slug)
    else:
        form = ReviewForm(instance=existing)
    
    return render(request, 'movies/review_form.html', {
        'form': form,
        'movie': movie,
        'existing': existing
    })


def movie_discovery(request):
    movies = Movie.objects.filter(is_active=True).distinct()
    genres = Genre.objects.all()
    languages = Language.objects.all()
    cities = Movie.objects.values_list('city', flat=True).distinct().order_by('city')
    
    # Search
    search_query = request.GET.get('q', '')
    if search_query:
        movies = movies.filter(Q(title__icontains=search_query) | Q(description__icontains=search_query) | Q(cast__name__icontains=search_query))
    
    # Genre filter
    genre_filter = request.GET.get('genre')
    if genre_filter:
        movies = movies.filter(genres__id=genre_filter)
    
    # Language filter
    language_filter = request.GET.get('language')
    if language_filter:
        movies = movies.filter(languages__id=language_filter)
    
    # City filter
    city_filter = request.GET.get('city')
    if city_filter:
        movies = movies.filter(city=city_filter)
    
    # Rating filter
    rating_min = request.GET.get('rating_min')
    if rating_min:
        movies = movies.filter(rating__gte=float(rating_min))
    
    # Release date filter
    release_from = request.GET.get('release_from', '')
    release_to = request.GET.get('release_to', '')
    if release_from:
        movies = movies.filter(release_date__gte=release_from)
    if release_to:
        movies = movies.filter(release_date__lte=release_to)
    
    # Show timings filter
    show_time = request.GET.get('show_time', '')
    if show_time:
        now = timezone.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        
        if show_time == 'morning':
            start = today_start.replace(hour=6)
            end = today_start.replace(hour=12)
        elif show_time == 'afternoon':
            start = today_start.replace(hour=12)
            end = today_start.replace(hour=17)
        elif show_time == 'evening':
            start = today_start.replace(hour=17)
            end = today_start.replace(hour=21)
        elif show_time == 'night':
            start = today_start.replace(hour=21)
            end = (today_start + timedelta(days=1)).replace(hour=6)
        
        movies = movies.filter(
            shows__show_time__gte=start,
            shows__show_time__lt=end
        ).distinct()
    
    # Sorting
    sort_by = request.GET.get('sort', 'popularity')
    sort_options = {
        'popularity': '-booking_count',
        'newest': '-release_date',
        'rating': '-rating',
        'price_low': 'min_price',
        'price_high': '-min_price'
    }
    movies = movies.annotate(booking_count=Count('shows__bookings', distinct=True)).order_by(sort_options.get(sort_by, '-booking_count'))
    
    # Pagination
    paginator = Paginator(movies, 12)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Recommended for You
    recommended = []
    if request.user.is_authenticated:
        user_bookings = Booking.objects.filter(user=request.user, status='confirmed')
        booked_movie_ids = list(user_bookings.values_list('show__movie__id', flat=True))
        if booked_movie_ids:
            booked_genres = Movie.objects.filter(id__in=booked_movie_ids).values_list('genres__id', flat=True).distinct()
            booked_languages = Movie.objects.filter(id__in=booked_movie_ids).values_list('languages__id', flat=True).distinct()
            recommended = Movie.objects.filter(
                Q(genres__id__in=booked_genres) | Q(languages__id__in=booked_languages),
                is_active=True
            ).exclude(id__in=booked_movie_ids).annotate(
                booking_count=Count('shows__bookings', distinct=True)
            ).order_by('-booking_count').distinct()[:6]
    
    # Query params for pagination links
    query_params = request.GET.copy()
    if 'page' in query_params:
        del query_params['page']
    
    return render(request, 'movies/discovery.html', {
        'movies': page_obj,
        'total_movies': paginator.count,
        'genres': genres,
        'languages': languages,
        'cities': cities,
        'recommended': recommended,
        'search_query': search_query,
        'selected_genre': genre_filter,
        'selected_language': language_filter,
        'selected_city': city_filter,
        'selected_rating': rating_min,
        'selected_sort': sort_by,
        'release_from': release_from,
        'release_to': release_to,
        'selected_show_time': show_time,
        'page_obj': page_obj,
        'query_params': query_params.urlencode(),
    })