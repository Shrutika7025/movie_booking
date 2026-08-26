#!/bin/bash
celery -A movie_booking worker --loglevel=info --concurrency=1 &
gunicorn movie_booking.wsgi:application --bind 0.0.0.0:$PORT