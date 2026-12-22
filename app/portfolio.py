from flask import (Blueprint, render_template, redirect, url_for,
                   flash, request, current_app, send_from_directory, abort, make_response)
from flask_login import login_required, current_user
from app import db
from app.models import PortfolioFile, ShareLink
from werkzeug.utils import secure_filename
import os
import uuid
from datetime import datetime
from app.auth import session_required

portfolio_bp = Blueprint('portfolio', __name__)


def allowed_file(filename):
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']
    )



CERT_ALLOWED = {'pdf', 'png', 'jpg', 'jpeg'}

def allowed_cert(filename):
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in CERT_ALLOWED
    )


def unique_filename(original_filename):
    ext = original_filename.rsplit('.', 1)[1].lower()
    return f"{uuid.uuid4().hex}.{ext}"


def save_cert_file(file_storage):
    """
    Validates and saves an uploaded certificate.
    Returns the stored filename string, or None if nothing was uploaded
    or the file type is not allowed.
    """
    if not file_storage or file_storage.filename == '':
        return None
    if not allowed_cert(file_storage.filename):
        flash(f'Certificate "{file_storage.filename}" is not allowed. '
              'Use PDF, PNG, JPG or JPEG.', 'danger')
        return None
    safe_name   = secure_filename(file_storage.filename)
    stored_name = unique_filename(safe_name)
    file_storage.save(
        os.path.join(current_app.config['UPLOAD_FOLDER'], stored_name)
    )
    return stored_name


# ══════════════════════════════════════════════════════════════════════════
# ROUTE: Dashboard
# ══════════════════════════════════════════════════════════════════════════
@portfolio_bp.route('/')
@portfolio_bp.route('/dashboard')
@session_required
def dashboard():
    files = PortfolioFile.query.filter_by(user_id=current_user.id)\
                           .order_by(PortfolioFile.created_at.desc())\
                           .all()

    share_link = ShareLink.query.filter_by(user_id=current_user.id).first()
    if not share_link:
        share_link = ShareLink(
            user_id=current_user.id,
            token=str(uuid.uuid4()),
            is_active=True
        )
        db.session.add(share_link)
        db.session.commit()

    grouped_files = {
        'Education': [f for f in files if f.is_education],
        'Project':   [f for f in files if f.is_project],
        'Skill':     [f for f in files if f.is_skill],
        'Course':    [f for f in files if f.is_course],
    }

    response = make_response(render_template(
        'portfolio/dashboard.html',
        files=files, grouped_files=grouped_files,
        share_link=share_link, current_year=datetime.utcnow().year
    ))
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response


# ══════════════════════════════════════════════════════════════════════════
# ROUTE: Upload / Edit Profile
# GET  → Show upload form
# POST → Save profile + handle certificate files for education & courses
# ══════════════════════════════════════════════════════════════════════════
@portfolio_bp.route('/upload', methods=['GET', 'POST'])
@session_required
def upload():
    if request.method == 'POST':

        # ── Personal fields ────────────────────────────────────────────────
        full_name = request.form.get('name', '').strip()
        if full_name:
            current_user.full_name = full_name
        current_user.bio     = request.form.get('about',   '').strip()
        current_user.dob     = request.form.get('dob',     '').strip()
        current_user.contact = request.form.get('contact', '').strip()
        current_user.address = request.form.get('address', '').strip()

        # ── Profile photo ──────────────────────────────────────────────────
        photo = request.files.get('file')
        if photo and photo.filename != '':
            if allowed_file(photo.filename):
                safe_name   = secure_filename(photo.filename)
                stored_name = unique_filename(safe_name)
                photo.save(os.path.join(current_app.config['UPLOAD_FOLDER'], stored_name))
                current_user.profile_pic = stored_name
            else:
                flash('Photo type not allowed.', 'danger')

        # ── Helper: save a category (without cert) ─────────────────────────
        def save_simple_entries(entries, **flags):
            PortfolioFile.query.filter_by(user_id=current_user.id, **flags).delete()
            for title, description in entries:
                if title:
                    db.session.add(PortfolioFile(
                        user_id=current_user.id,
                        title=title,
                        description=description,
                        **flags
                    ))

        # ── Helper: save entries that may carry a certificate file ──────────
        def save_entries_with_cert(titles, cert_files, existing_certs, **flags):
            """
            titles         — list of text values from the form
            cert_files     — list of FileStorage objects (one per row)
            existing_certs — list of already-stored filenames (hidden inputs)
            flags          — is_education / is_course etc.
            """
            PortfolioFile.query.filter_by(user_id=current_user.id, **flags).delete()

            for i, title in enumerate(titles):
                title = title.strip()
                if not title:
                    continue

                # Try to get the newly uploaded cert for this row
                cert_storage = cert_files[i] if i < len(cert_files) else None
                cert_stored  = save_cert_file(cert_storage)

                # If no new file, fall back to whatever was already stored
                if cert_stored is None:
                    cert_stored = existing_certs[i].strip() if i < len(existing_certs) else ''
                    cert_stored = cert_stored or None  # normalise empty string → None

                db.session.add(PortfolioFile(
                    user_id   = current_user.id,
                    title     = title,
                    cert_file = cert_stored,
                    **flags
                ))

        # ── Education (with certificate) ───────────────────────────────────
        edu_titles    = request.form.getlist('education[]')
        edu_certs     = request.files.getlist('education_cert[]')
        edu_existing  = request.form.getlist('education_cert_existing[]')
        save_entries_with_cert(
            edu_titles, edu_certs, edu_existing,
            is_education=True
        )

        # ── Skills (no certificate) ────────────────────────────────────────
        save_simple_entries(
            [(s.strip(), '') for s in request.form.getlist('skills[]')],
            is_skill=True
        )

        # ── Courses / Certifications (with certificate) ────────────────────
        course_titles   = request.form.getlist('courses[]')
        course_certs    = request.files.getlist('course_cert[]')
        course_existing = request.form.getlist('course_cert_existing[]')
        save_entries_with_cert(
            course_titles, course_certs, course_existing,
            is_course=True
        )

        # ── Projects (no certificate) ──────────────────────────────────────
        titles = request.form.getlist('projects[]')
        descs  = request.form.getlist('projects_desc[]')
        paired = list(zip(titles, descs + [''] * len(titles)))
        save_simple_entries(
            [(t.strip(), d.strip()) for t, d in paired],
            is_project=True
        )

        db.session.commit()
        flash('Profile saved successfully!', 'success')
        return redirect(url_for('portfolio.dashboard'))

    # ── GET: build existing data for the form ──────────────────────────────
    files = PortfolioFile.query.filter_by(user_id=current_user.id).all()

    existing = {
        'education': [f for f in files if f.is_education],
        'projects':  [f for f in files if f.is_project],
        'skills':    [f for f in files if f.is_skill],
        'courses':   [f for f in files if f.is_course],
    }

    return render_template(
        'portfolio/upload.html',
        user     = current_user,
        existing = existing
    )


# ══════════════════════════════════════════════════════════════════════════
# ROUTE: Delete Entry
# ══════════════════════════════════════════════════════════════════════════
@portfolio_bp.route('/delete/<int:file_id>', methods=['POST'])
@session_required
def delete_file(file_id):
    portfolio_file = PortfolioFile.query.get_or_404(file_id)
    if portfolio_file.user_id != current_user.id:
        abort(403)

    # Remove the cert file from disk if it exists
    if portfolio_file.cert_file:
        cert_path = os.path.join(current_app.config['UPLOAD_FOLDER'],
                                 portfolio_file.cert_file)
        if os.path.exists(cert_path):
            os.remove(cert_path)

    db.session.delete(portfolio_file)
    db.session.commit()
    flash(f'"{portfolio_file.title}" has been deleted.', 'info')
    return redirect(url_for('portfolio.dashboard'))


# ══════════════════════════════════════════════════════════════════════════
# ROUTE: Serve uploaded files (photos + certificates)
# ══════════════════════════════════════════════════════════════════════════
@portfolio_bp.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)


# ══════════════════════════════════════════════════════════════════════════
# ROUTE: Regenerate Share Link
# ══════════════════════════════════════════════════════════════════════════
@portfolio_bp.route('/regenerate-link', methods=['POST'])
@session_required
def regenerate_link():
    share_link = ShareLink.query.filter_by(user_id=current_user.id).first()
    if share_link:
        share_link.token      = str(uuid.uuid4())
        share_link.is_clicked = False
        share_link.clicked_at = None
        share_link.is_active  = True
        db.session.commit()
        flash('New share link generated. Previous link is now dead.', 'info')
    return redirect(url_for('portfolio.dashboard'))


# ══════════════════════════════════════════════════════════════════════════
# ROUTE: Toggle Share Link
# ══════════════════════════════════════════════════════════════════════════
@portfolio_bp.route('/toggle-sharing', methods=['POST'])
@session_required
def toggle_sharing():
    share_link = ShareLink.query.filter_by(user_id=current_user.id).first()
    if share_link:
        share_link.is_active = not share_link.is_active
        db.session.commit()
        status = 'enabled' if share_link.is_active else 'disabled'
        flash(f'Portfolio sharing has been {status}.', 'info')
    return redirect(url_for('portfolio.dashboard'))