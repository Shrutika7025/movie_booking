🎬 MovieBook
Online movie ticket booking platform built with Django and Razorpay.
 Django 

 Python 

 PostgreSQL 

 Razorpay 

✨ Features
Browse movies with posters, ratings & showtimes
Interactive seat selection map
Secure payments via Razorpay (test mode)
Booking history & ticket downloads
User registration & authentication
Admin panel for movies, shows, bookings & payments
Analytics dashboard
Email notifications via SMTP
Background tasks with Celery

🛠 Tech Stack
Table
Layer	Technology
Backend	Django 5.0.6
Database	PostgreSQL / SQLite
Payments	Razorpay
Tasks	Celery + SQLite
Frontend	HTML, CSS, JavaScript

📁 Project Structure
plain
movie_booking/
├── bookings/           # Seat reservation & booking logic
├── core/               # Base templates & shared utilities
├── dashboard/          # Analytics dashboard
├── media/              # Uploaded movie posters
├── movie_booking/      # Project settings & root URLs
├── movies/             # Movie catalog & discovery
├── payments/           # Razorpay integration
├── static/             # CSS, JS, images
├── templates/          # Base HTML templates
├── tickets/            # Ticket generation & downloads
├── users/              # Custom user authentication
├── venv/               # Virtual environment
├── .env                # Environment variables
├── celerydb.sqlite     # Celery task database
├── db.sqlite3          # SQLite database (if used)
├── manage.py           # Django management script
├── README.md           # This file
└── requirements.txt    # Python dependencies

🚀 Local Setup
Prerequisites: Python 3.12+, PostgreSQL 15+ (or use SQLite)
bash
# 1. Clone repo
git clone https://github.com/yourusername/movie_booking.git
cd movie_booking

# 2. Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate     # macOS/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create .env file (see below)

# 5. Run migrations
python manage.py migrate

# 6. Create superuser
python manage.py createsuperuser

# 7. Start server
python manage.py runserver
Visit: http://127.0.0.1:8000/
.env file
env
SECRET_KEY=your-secret-key-here
DEBUG=True

# Database (PostgreSQL)
DB_NAME=movie_booking_db
DB_USER=postgres
DB_PASSWORD=your-db-password
DB_HOST=localhost
DB_PORT=5432

# Razorpay (Test Mode)
RAZORPAY_KEY_ID=rzp_test_xxxxxxxxxxxx
RAZORPAY_KEY_SECRET=your-test-secret
RAZORPAY_WEBHOOK_SECRET=your-webhook-secret

# Email (Gmail SMTP)
EMAIL_HOST_USER=your_email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# Celery
CELERY_BROKER_URL=sqla+sqlite:///celerydb.sqlite

🎛 Admin Panel
Django admin is available at:
plain
http://127.0.0.1:8000/admin/
Login: Use the superuser credentials created during setup (python manage.py createsuperuser)
Manage from Admin:
Movies, genres, cast & crew
Theaters, screens & show timings
Bookings & seat reservations
Users & user profiles
Payments & transactions

📊 Dashboard
The analytics dashboard is available at:
plain
http://127.0.0.1:8000/dashboard/
(Requires login. Access depends on your dashboard app's URL configuration and permissions.)
💳 Test Cards (Razorpay Test Mode)
Table
Result	Card Number	Expiry	CVV	OTP
✅ Success	5267 3181 8797 5449	Any future	Any 3 digits	1234
❌ Fail	4111 1111 1111 1111	Any future	Any 3 digits	—
⚠️ Do NOT use real cards in test mode.

🌐 Deploy on Render
This project is deployed on Render.

Steps to deploy:
1. Push code to GitHub
2. Go to [render.com](https://render.com) and create a new Web Service
3. Connect your GitHub repository
4. Set Build Command: `pip install -r requirements.txt`
5. Set Start Command: `gunicorn movie_booking.wsgi:application`
6. Add environment variables in Render Dashboard:
   - `DATABASE_URL` (PostgreSQL)
   - `SECRET_KEY`
   - `RAZORPAY_KEY_ID`
   - `RAZORPAY_KEY_SECRET`
   - `EMAIL_HOST_USER`
   - `EMAIL_HOST_PASSWORD`
   - `REDIS_URL` (for Celery)
7. Deploy

Live URL: https://movie-booking-atwa.onrender.com