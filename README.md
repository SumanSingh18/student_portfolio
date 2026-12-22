# ProfileX — Student Portfolio

A Flask web application for students to build and manage their academic and professional portfolios, featuring one-time share links with real-time owner approval ("doorbell" access control) via Flask-SocketIO.

## Features

- **Authentication & Session Timeout**
  - User registration with server-side validation for full name, email, and strong passwords (10–128 characters, uppercase, lowercase, digit, special character, no whitespace, and common-password checks).
  - Password hashing with `Flask-Bcrypt` and session management via `Flask-Login`.
  - Automatic 2-minute inactivity timeout (`SESSION_TIMEOUT_MINUTES = 2`) backed by `/auth/check-session` polling.
- **Portfolio Management**
  - Edit personal profile details (`full_name`, `bio`, `dob`, `contact`, `address`) and upload a profile photo.
  - Organize entries across four categories: **Education**, **Projects**, **Skills**, and **Courses / Certifications**.
  - Attach certificate files (`pdf`, `png`, `jpg`, `jpeg`) to Education and Course entries (max upload size: 16 MB).
- **One-Time Share Links & Real-Time Approval**
  - Each user has a unique UUID share link (`/share/<token>`) that can be toggled on/off (`/toggle-sharing`) or regenerated (`/regenerate-link`).
  - Share links are **one-time use** (`is_clicked`): once opened, subsequent visits display a "Link Already Used" page until the owner generates a new link.
  - Opening an active link triggers a real-time `view_request` Socket.IO notification to the owner's dashboard and places the viewer on a blurred preview page with a 60-second countdown (`VIEW_REQUEST_TIMEOUT = 60`).
  - Approving a request grants the viewer access to `/portfolio/<viewer_token>` for **1 hour** (`VIEWER_SESSION_DURATION = 1 hour`), while rejecting immediately notifies the viewer via Socket.IO.

## Tech Stack

- **Backend:** Python, Flask, Flask-SQLAlchemy, Flask-Login, Flask-Bcrypt, Flask-SocketIO (`threading` async mode)
- **Database:** MySQL (`PyMySQL`) via SQLAlchemy
- **Configuration:** `python-dotenv`
- **Frontend:** Jinja2 templates, HTML, CSS, JavaScript, Socket.IO client

## Project Structure

```text
student_portfolio/
├── app/
│   ├── __init__.py          # App factory, extensions, blueprint registration
│   ├── auth.py              # Auth routes, validation, 2-minute session timeout
│   ├── models.py            # User, PortfolioFile, ShareLink, ViewRequest models
│   ├── portfolio.py         # Dashboard, profile/upload, delete, share link controls
│   ├── share.py             # One-time share link & approve/reject viewer routes
│   ├── socket_events.py     # Socket.IO owner and viewer room handlers
│   ├── .env.example         # Sample environment variables
│   ├── static/              # CSS, JS, and static uploads
│   └── templates/           # Auth, portfolio, and viewer HTML templates
├── database/
│   └── student_portfolio.sql # MySQL schema and sample dump
├── config.py                # Flask, SQLAlchemy, upload, and timeout configuration
├── requirements.txt         # Python dependencies
└── run.py                   # Application entry point (runs SocketIO server)
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/SumanSingh18/student_portfolio.git
cd student_portfolio
```

### 2. Create a virtual environment and install dependencies

```bash
python -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the project root (see `app/.env.example`):

```env
SECRET_KEY=your-secret-key-here
DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/student_portfolio
```

### 4. Set up the database

Create the `student_portfolio` database in MySQL (and optionally import `database/student_portfolio.sql`). Tables are also created automatically on startup via `db.create_all()` in `create_app()`.

```bash
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS student_portfolio;"
mysql -u root -p student_portfolio < database/student_portfolio.sql
```

### 5. Run the application

```bash
python run.py
```

The app starts on `http://localhost:5000` (`host='0.0.0.0'`, `port=5000`).

## Main Routes

| Route | Method(s) | Description |
| --- | --- | --- |
| `/auth/register` | `GET`, `POST` | Register a new student account and create a share link |
| `/auth/login` | `GET`, `POST` | Log in to the portfolio dashboard |
| `/auth/logout` | `GET` | Log out and clear session |
| `/`, `/dashboard` | `GET` | Owner dashboard with grouped portfolio items and share controls |
| `/upload` | `GET`, `POST` | Edit profile info and manage Education, Projects, Skills, Courses |
| `/delete/<file_id>` | `POST` | Delete a portfolio entry and its uploaded certificate |
| `/regenerate-link` | `POST` | Generate a new one-time share token |
| `/toggle-sharing` | `POST` | Enable or disable portfolio sharing |
| `/share/<token>` | `GET` | Viewer entry point (one-time link + owner approval request) |
| `/approve/<vr_id>` | `POST` | Approve a pending view request |
| `/reject/<vr_id>` | `POST` | Reject a pending view request |
| `/portfolio/<viewer_token>` | `GET` | Full portfolio view for approved viewers (valid for 1 hour) |
