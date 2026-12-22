from flask import Blueprint, render_template, redirect, url_for, flash, request, session, make_response, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from app import db, bcrypt
from app.models import User, ShareLink
from datetime import datetime, timedelta
from functools import wraps
import uuid
import re
from flask import make_response

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')


# ══════════════════════════════════════════════════════════════════════════
# SESSION TIMEOUT — 2 minutes of inactivity
# ══════════════════════════════════════════════════════════════════════════
SESSION_TIMEOUT_MINUTES = 2

def session_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in to continue.', 'info')
            return redirect(url_for('auth.login'))

        last_active = session.get('last_active')
        if last_active:
            elapsed = datetime.utcnow() - datetime.fromisoformat(last_active)
            if elapsed > timedelta(minutes=SESSION_TIMEOUT_MINUTES):
                logout_user()
                session.clear()
                flash('Session expired due to inactivity. Please log in again.', 'info')
                return redirect(url_for('auth.login'))

        session['last_active'] = datetime.utcnow().isoformat()
        return f(*args, **kwargs)
    return decorated_function


# ══════════════════════════════════════════════════════════════════════════
# VALIDATION FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════

def validate_name(name):
    """
    Rules:
    1. Cannot be empty
    2. Must contain only letters, spaces, and dots (e.g. 'A. Smith')
    3. Must have at least two words, each starting with an uppercase letter
       e.g. 'John Doe'   → valid
            'john doe'   → invalid
            'John123'    → invalid
            'J'          → invalid
    """
    if not name or name.strip() == '':
        return False, ['You must provide a Full Name.']

    if not re.match(r'^[A-Za-z\s\.]+$', name):
        return False, ['Name must contain only letters (digits and symbols are not allowed).']

    pat = r'^[A-Z](\.)? [a-z]* (\s)[A-Z][a-z]+(\s)?[A-Z]?[a-z]*$'
    pat = r'^[A-Z](\.)?[a-z]*(\s)[A-Z][a-z]+(\s)?[A-Z]?[a-z]*$'
    if not re.match(pat, name):
        return False, ["Name must be in proper format e.g. 'John Doe' (First and Last name, both starting with capital letter)."]

    return True, []


def validate_password(password):
    """
    IMPROVED password strength rules:

    1. Cannot be empty
    2. Minimum 10 characters (was 8–12; no upper cap — longer = stronger)
    3. Maximum 128 characters (bcrypt hard limit is 72; 128 gives UX room)
    4. At least one lowercase letter (a-z)
    5. At least one uppercase letter (A-Z)
    6. At least one digit (0-9)
    7. At least one special character from: @#$%^&*!_-+=?
       (expanded from original 6 symbols)
    8. No whitespace allowed (prevents paste-with-space accidents)
    9. Must not be a commonly used password (basic blocklist check)

    ISSUES FIXED vs original:
    - Original cap of 12 chars was too short — modern guidance (NIST SP 800-63B)
      recommends allowing long passwords, not capping them.
    - Original special-char set (@#$%^&*) was too narrow; added !_-+=?
    - Added whitespace rejection rule.
    - Added common-password blocklist.

    e.g. 'Pass@12345'        → valid
         'password'          → invalid (no uppercase, no number, no special)
         'Pass@123'          → invalid (too short — under 10)
         'Pass@1234 extra'   → invalid (contains space)
         'Password1!'        → invalid if in blocklist
    """
    errors = []

    if not password:
        return False, ['You must enter a password.']

    # Rule: no whitespace
    if re.search(r'\s', password):
        errors.append('Password must not contain spaces or whitespace.')

    # Rule: length 10–128
    if len(password) < 10:
        errors.append('Password must be at least 10 characters long.')
    if len(password) > 128:
        errors.append('Password must not exceed 128 characters.')

    if errors:
        return False, errors

    # Rule: character-class checks (individual, so each missing class is reported)
    if not re.search(r'[a-z]', password):
        errors.append('Password must contain at least one lowercase letter (a-z).')

    if not re.search(r'[A-Z]', password):
        errors.append('Password must contain at least one uppercase letter (A-Z).')

    if not re.search(r'[0-9]', password):
        errors.append('Password must contain at least one digit (0-9).')

    SPECIAL_CHARS = r'[@#$%^&*!_\-+=?]'
    if not re.search(SPECIAL_CHARS, password):
        errors.append('Password must contain at least one special character: @ # $ % ^ & * ! _ - + = ?')

    if errors:
        return False, errors

    # Rule: common-password blocklist (expand as needed)
    COMMON_PASSWORDS = {
        'Password1!', 'Password1@', 'P@ssword1', 'P@ssw0rd',
        'Admin@1234', 'Welcome1!', 'Qwerty@123', 'Hello@123',
        'Test@12345', 'India@123', 'Summer@2024', 'Winter@2024',
    }
    if password in COMMON_PASSWORDS:
        errors.append('This password is too common. Please choose a more unique password.')

    if errors:
        return False, errors

    return True, []


def validate_email(email):
    """
    Rules:
    1. Standard email format
    2. Must have @ symbol
    3. Must have domain with dot
    """
    if not email or email.strip() == '':
        return False, ['Email is required.']

    pattern = r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        return False, ['Invalid email address. Please enter a valid email (e.g. john@example.com).']

    return True, []


def validate_confirm_password(password, confirm):
    if password != confirm:
        return False, ['Passwords do not match. Please re-enter.']
    return True, []


# ══════════════════════════════════════════════════════════════════════════
# ROUTE: Register
# ══════════════════════════════════════════════════════════════════════════
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('portfolio.dashboard'))

    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email     = request.form.get('email',     '').strip().lower()
        password  = request.form.get('password',  '')
        confirm   = request.form.get('confirm_password', '')

        all_errors = []

        name_valid, name_errors = validate_name(full_name)
        if not name_valid:
            all_errors.extend(name_errors)

        email_valid, email_errors = validate_email(email)
        if not email_valid:
            all_errors.extend(email_errors)
        else:
            existing = User.query.filter_by(email=email).first()
            if existing:
                all_errors.append('An account with this email already exists.')

        pwd_valid, pwd_errors = validate_password(password)
        if not pwd_valid:
            all_errors.extend(pwd_errors)

        confirm_valid, confirm_errors = validate_confirm_password(password, confirm)
        if not confirm_valid:
            all_errors.extend(confirm_errors)

        if all_errors:
            for error in all_errors:
                flash(error, 'danger')
            return render_template('auth/register.html',
                                   full_name = full_name,
                                   email     = email)

        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')

        new_user = User(
            full_name     = full_name,
            email         = email,
            password_hash = hashed_password
        )
        db.session.add(new_user)
        db.session.flush()

        share_link = ShareLink(
            user_id = new_user.id,
            token   = str(uuid.uuid4())
        )
        db.session.add(share_link)
        db.session.commit()

        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html')


# ══════════════════════════════════════════════════════════════════════════
# ROUTE: Login
# ══════════════════════════════════════════════════════════════════════════
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated and session.get('last_active'):
        return redirect(url_for('portfolio.dashboard'))

    if request.method == 'POST':
        email    = request.form.get('email',    '').strip().lower()
        password = request.form.get('password', '')

        all_errors = []

        email_valid, email_errors = validate_email(email)
        if not email_valid:
            all_errors.extend(email_errors)

        if not password:
            all_errors.append('You must enter a password.')

        if all_errors:
            for error in all_errors:
                flash(error, 'danger')
            return render_template('auth/login.html', email=email)

        user = User.query.filter_by(email=email).first()

        if user and bcrypt.check_password_hash(user.password_hash, password):
            login_user(user, remember=False)
            session['last_active'] = datetime.utcnow().isoformat()
            session['login_time']  = datetime.utcnow().isoformat()
            session.permanent      = True

            flash(f'Welcome back, {user.full_name}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('portfolio.dashboard'))
        else:
            flash('Invalid email or password. Please try again.', 'danger')

    return render_template('auth/login.html')


# ══════════════════════════════════════════════════════════════════════════
# ROUTE: Logout
# ══════════════════════════════════════════════════════════════════════════
@auth_bp.route('/logout')
def logout():
    logout_user()
    session.clear()
    session.modified = True
    flash('You have been logged out successfully.', 'info')
    response = make_response(redirect(url_for('auth.login')))
    response.delete_cookie('session')
    response.delete_cookie('remember_token')
    return response


# ══════════════════════════════════════════════════════════════════════════
# ROUTE: Session expired
# ══════════════════════════════════════════════════════════════════════════
@auth_bp.route('/session-expired')
def session_expired():
    logout_user()
    session.clear()
    flash('Session expired due to inactivity. Please log in again.', 'info')
    return redirect(url_for('auth.login'))


# ══════════════════════════════════════════════════════════════════════════
# ROUTE: Check Session (polled by dashboard every 20s)
# ══════════════════════════════════════════════════════════════════════════
@auth_bp.route('/check-session')
def check_session():
    if not current_user.is_authenticated:
        return jsonify({'valid': False})

    last_active = session.get('last_active')
    if not last_active:
        return jsonify({'valid': False})

    elapsed = datetime.utcnow() - datetime.fromisoformat(last_active)
    if elapsed > timedelta(minutes=SESSION_TIMEOUT_MINUTES):
        return jsonify({'valid': False})

    return jsonify({'valid': True})