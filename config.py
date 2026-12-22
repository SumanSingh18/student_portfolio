import os
from dotenv import load_dotenv
from datetime import timedelta
PERMANENT_SESSION_LIFETIME = timedelta(minutes=2)
load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # ── Security ───────────────────────────────────────────────────────────
    SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-here')

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'mysql+pymysql://root:password@localhost:3306/student_portfolio'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ── File Uploads ───────────────────────────────────────────────────────
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'app', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'docx', 'txt'} 

    # ── SocketIO ───────────────────────────────────────────────────────────
    SOCKETIO_ASYNC_MODE = 'threading'

    # ── Share Link / ViewRequest ───────────────────────────────────────────
    VIEW_REQUEST_TIMEOUT = 60  # seconds owner has to approve/reject
    VIEWER_SESSION_DURATION = timedelta(hours=1)