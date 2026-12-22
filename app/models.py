from app import db, login_manager
from flask_login import UserMixin
from datetime import datetime, timedelta
from config import Config
import uuid


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ═══════════════════════════════════════════════════════════════════════════
# TABLE 1: User
# ═══════════════════════════════════════════════════════════════════════════
class User(db.Model, UserMixin):
    __tablename__ = 'users'

    id            = db.Column(db.Integer, primary_key=True)
    full_name     = db.Column(db.String(120), nullable=False)
    email         = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    bio           = db.Column(db.Text, nullable=True)
    profile_pic   = db.Column(db.String(255), nullable=True)
    dob     = db.Column(db.String(20), nullable=True)
    contact = db.Column(db.String(20), nullable=True)
    address = db.Column(db.Text,       nullable=True)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    files      = db.relationship('PortfolioFile', backref='owner', lazy=True,
                                  cascade='all, delete-orphan')
    share_link = db.relationship('ShareLink', backref='owner', uselist=False,
                                  cascade='all, delete-orphan')

    def __repr__(self):
        return f'<User {self.email}>'


# ═══════════════════════════════════════════════════════════════════════════
# TABLE 2: PortfolioFile
# ═══════════════════════════════════════════════════════════════════════════
class PortfolioFile(db.Model):
    __tablename__ = 'portfolio_files'

    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title       = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    cert_file   = db.Column(db.String(255), nullable=True)
    is_education = db.Column(db.Boolean, default=False)
    is_project   = db.Column(db.Boolean, default=False)
    is_skill     = db.Column(db.Boolean, default=False)
    is_course    = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<PortfolioFile {self.title}>'


# ═══════════════════════════════════════════════════════════════════════════
# TABLE 3: ShareLink
# ═══════════════════════════════════════════════════════════════════════════
class ShareLink(db.Model):
    __tablename__ = 'share_links'

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    token      = db.Column(db.String(36), unique=True, nullable=False,
                            default=lambda: str(uuid.uuid4()))
    is_active  = db.Column(db.Boolean,  default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # ── ONE TIME LINK ──────────────────────────────────────────────────────
    # is_clicked → becomes True the moment first viewer opens the link
    # clicked_at → timestamp of when it was first clicked
    # After is_clicked = True, any new visitor gets a "Link Already Used" page
    # Owner must regenerate a new link to share again
    is_clicked = db.Column(db.Boolean,  default=False)
    clicked_at = db.Column(db.DateTime, nullable=True)

    def __repr__(self):
        return f'<ShareLink token={self.token} clicked={self.is_clicked}>'


# ═══════════════════════════════════════════════════════════════════════════
# TABLE 4: ViewRequest
# Doorbell system + Device Fingerprint 2FA
# ═══════════════════════════════════════════════════════════════════════════
class ViewRequest(db.Model):
    __tablename__ = 'view_requests'

    id            = db.Column(db.Integer, primary_key=True)
    share_link_id = db.Column(db.Integer, db.ForeignKey('share_links.id'), nullable=False)
    viewer_token  = db.Column(db.String(36),  unique=True, nullable=False,
                               default=lambda: str(uuid.uuid4()))

    # ── STATUS ────────────────────────────────────────────────────────────
    # pending  → waiting for owner to approve or reject
    # approved → owner approved, fingerprint check next
    # rejected → owner rejected
    # expired  → countdown ran out before owner responded
    
    status = db.Column(
        db.Enum('pending', 'approved', 'rejected', 'expired'),
        default='pending',
        nullable=False
    )

    requested_at      = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at        = db.Column(db.DateTime, nullable=False)
    access_expires_at = db.Column(db.DateTime, nullable=True)

    share_link = db.relationship('ShareLink', backref='view_requests')

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if not self.expires_at:
            self.expires_at = datetime.utcnow() + timedelta(
                seconds=Config.VIEW_REQUEST_TIMEOUT
            )

    @property
    def is_expired(self):
        """Has the 60 second countdown passed?"""
        return datetime.utcnow() > self.expires_at

    @property
    def seconds_remaining(self):
        """Seconds left on the countdown for the viewer's waiting page."""
        remaining = (self.expires_at - datetime.utcnow()).total_seconds()
        return max(0, int(remaining))

    @property
    def is_access_valid(self):
        """
        Full access check — ALL three conditions must be true:
        1. Owner approved
        3. 1 hour access window not expired
        """
        if self.status != 'approved':
            return False
        if not self.access_expires_at:
            return False
        return datetime.utcnow() < self.access_expires_at

    def __repr__(self):
        return f'<ViewRequest token={self.viewer_token} status={self.status}>'