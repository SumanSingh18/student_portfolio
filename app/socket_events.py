from flask_socketio import join_room, leave_room
from flask_login import current_user
from app import socketio


# ══════════════════════════════════════════════════════════════════════════
# Owner joins their notification room
# Receives: view_request events (doorbell)
# ══════════════════════════════════════════════════════════════════════════
@socketio.on('join_owner_room')
def on_join_owner_room(data):
    if current_user.is_authenticated:
        room = f'user_{current_user.id}'
        join_room(room)


# ══════════════════════════════════════════════════════════════════════════
# Viewer joins their personal room
# Receives: request_approved, request_rejected events
# ══════════════════════════════════════════════════════════════════════════
@socketio.on('join_viewer_room')
def on_join_viewer_room(data):
    viewer_token = data.get('viewer_token')
    if viewer_token:
        room = f'viewer_{viewer_token}'
        join_room(room)


@socketio.on('disconnect')
def on_disconnect():
    pass