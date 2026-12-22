from flask import Blueprint, render_template, redirect, url_for, request, abort, session
from app import db, socketio
from app.models import ShareLink, ViewRequest, PortfolioFile
from datetime import datetime, timedelta
from config import Config
import uuid

share_bp = Blueprint('share', __name__)


@share_bp.route('/share/<token>')
def view_share(token):
    share_link = ShareLink.query.filter_by(token=token).first_or_404()

    if not share_link.is_active:
        return render_template('viewer/portfolio_closed.html')

    if share_link.is_clicked:
        return render_template('viewer/link_used.html')

    now = datetime.utcnow()
    view_request = ViewRequest(
        share_link_id = share_link.id,
        viewer_token  = str(uuid.uuid4()),
        expires_at    = now + timedelta(seconds=Config.VIEW_REQUEST_TIMEOUT)
    )

    share_link.is_clicked = True
    share_link.clicked_at = now

    db.session.add(view_request)
    db.session.commit()

    socketio.emit('view_request', {
        'request_id':   view_request.id,
        'viewer_token': view_request.viewer_token,
        'seconds':      Config.VIEW_REQUEST_TIMEOUT
    }, room=f'user_{share_link.user_id}')

    files = PortfolioFile.query.filter_by(user_id=share_link.user_id).all()
    grouped_files = {
        'Education': [f for f in files if f.is_education],
        'Project':   [f for f in files if f.is_project],
        'Skill':     [f for f in files if f.is_skill],
        'Course':    [f for f in files if f.is_course],
    }

    return render_template('viewer/blurred_view.html',
        view_request=view_request,
        grouped_files=grouped_files,
        owner=share_link.owner
    )


@share_bp.route('/approve/<int:vr_id>', methods=['POST'])
def approve_request(vr_id):
    vr = ViewRequest.query.get_or_404(vr_id)
    if vr.is_expired:
        vr.status = 'expired'
        db.session.commit()
        return {'ok': False, 'reason': 'expired'}, 400
    vr.status = 'approved'
    vr.access_expires_at = datetime.utcnow() + timedelta(hours=1)
    db.session.commit()
    socketio.emit('request_approved', {
        'redirect': url_for('share.portfolio_view', viewer_token=vr.viewer_token)
    }, room=f'viewer_{vr.viewer_token}')
    return {'ok': True}, 200


@share_bp.route('/reject/<int:vr_id>', methods=['POST'])
def reject_request(vr_id):
    vr = ViewRequest.query.get_or_404(vr_id)
    vr.status = 'rejected'
    db.session.commit()
    socketio.emit('request_rejected', {}, room=f'viewer_{vr.viewer_token}')
    return {'ok': True}, 200


@share_bp.route('/portfolio/<viewer_token>')
def portfolio_view(viewer_token):
    vr = ViewRequest.query.filter_by(viewer_token=viewer_token).first_or_404()
    if not vr.is_access_valid:
        abort(403)
    files = PortfolioFile.query.filter_by(user_id=vr.share_link.user_id).all()
    grouped_files = {
        'Education': [f for f in files if f.is_education],
        'Project':   [f for f in files if f.is_project],
        'Skill':     [f for f in files if f.is_skill],
        'Course':    [f for f in files if f.is_course],
    }
    return render_template('viewer/portfolio_view.html',
                           grouped_files=grouped_files,
                           owner=vr.share_link.owner,
                           vr=vr)


@share_bp.route('/portfolio/<viewer_token>/check-access')
def check_access(viewer_token):
    vr = ViewRequest.query.filter_by(viewer_token=viewer_token).first_or_404()
    return {'valid': vr.is_access_valid}


@share_bp.route('/portfolio-closed')
def portfolio_closed():
    return render_template('viewer/portfolio_closed.html')