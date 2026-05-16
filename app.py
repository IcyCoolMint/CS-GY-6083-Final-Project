from flask import Flask, render_template, request, session, redirect, url_for, jsonify, flash
from functools import wraps
import logging
import os

from config import config
from database import Database
from auth import register_user, login_user, AuthError
import database as db_operations
from utils import (
    sanitize_input, sanitize_html, login_required, get_session_user,
    format_timestamp, sanitize_channel_name, sanitize_message_body,
    sanitize_workspace_name, get_pagination
)

app = Flask(__name__)

env = os.environ.get('FLASK_ENV', 'development')
app.config.from_object(config.get(env, 'development'))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.before_request
def init_db():
    if not hasattr(app, 'db_initialized'):
        try:
            Database.initialize(
                app.config['DB_HOST'],
                app.config['DB_PORT'],
                app.config['DB_NAME'],
                app.config['DB_USER'],
                app.config['DB_PASSWORD']
            )
            app.db_initialized = True
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            return "Database connection error", 500


@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404


@app.errorhandler(500)
def server_error(error):
    logger.error(f"Server error: {error}")
    return render_template('500.html'), 500


@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration"""
    if request.method == 'POST':
        email = sanitize_input(request.form.get('email', ''), 255)
        username = sanitize_input(request.form.get('username', ''), 50)
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        try:
            user_id = register_user(email, username, password, confirm_password)
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except AuthError as e:
            flash(str(e), 'danger')
    
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if request.method == 'POST':
        email = request.form.get('email', '')
        password = request.form.get('password', '')
        
        try:
            user = login_user(email, password)
            session['user_id'] = user['user_id']
            session['username'] = user['username']
            session['email'] = user['email']
            session.permanent = True
            
            flash(f'Welcome, {user["username"]}!', 'success')
            return redirect(url_for('dashboard'))
        except AuthError as e:
            flash(str(e), 'danger')
    
    return render_template('login.html')


@app.route('/logout', methods=['GET', 'POST'])
@login_required
def logout():
    """User logout"""
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))


#Main Routes

@app.route('/')
def index():
    """Home page - redirect to dashboard if logged in"""
    if get_session_user():
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    """Dashboard showing user's workspaces"""
    user_id = get_session_user()
    
    try:
        workspaces = db_operations.get_user_workspaces(user_id)
    except Exception as e:
        logger.error(f"Error fetching workspaces: {e}")
        flash('Error loading workspaces', 'danger')
        workspaces = []
    
    return render_template('dashboard.html', 
                         workspaces=workspaces,
                         username=session.get('username'))


@app.route('/invitations')
@login_required
def view_invitations():
    """View pending workspace invitations"""
    email = session.get('email')    
    user_id = get_session_user()
    
    try:
        invitations = db_operations.get_pending_invitations_for_user(email)
    except Exception as e:
        logger.error(f"Error fetching invitations: {e}")
        flash('Error loading invitations', 'danger')
        invitations = []
    
    return render_template('invitations.html', 
                         invitations=invitations,
                         username=session.get('username'))


@app.route('/accept-invitation/<int:workspace_id>', methods=['POST'])
@login_required
def accept_invitation(workspace_id):
    """Accept a workspace invitation"""
    user_id = get_session_user()
    email = session.get('email')
    
    try:
        db_operations.accept_workspace_invitation(user_id, email, workspace_id)
        flash('You have joined the workspace!', 'success')
        return redirect(url_for('view_workspace', workspace_id=workspace_id))
    except Exception as e:
        logger.error(f"Error accepting invitation: {e}")
        flash('Error accepting invitation', 'danger')
        return redirect(url_for('view_invitations'))


#Workspace ROutes

@app.route('/workspace/create', methods=['GET', 'POST'])
@login_required
def create_workspace():
    """Create a new workspace"""
    user_id = get_session_user()
    
    if request.method == 'POST':
        name = sanitize_workspace_name(request.form.get('name', ''))
        description = sanitize_input(request.form.get('description', ''), 1000)
        
        if not name:
            flash('Invalid workspace name', 'danger')
            return render_template('create_workspace.html')
        
        try:
            workspace_id = db_operations.create_workspace(user_id, name, description)
            flash('Workspace created successfully!', 'success')
            return redirect(url_for('view_workspace', workspace_id=workspace_id))
        except Exception as e:
            logger.error(f"Error creating workspace: {e}")
            flash('Error creating workspace', 'danger')
    
    return render_template('create_workspace.html')


@app.route('/workspace/<int:workspace_id>')
@login_required
def view_workspace(workspace_id):
    """View a workspace"""
    user_id = get_session_user()
    
    try:
        # Check if user is member
        if not db_operations.is_workspace_member(user_id, workspace_id):
            flash('You do not have access to this workspace', 'danger')
            return redirect(url_for('dashboard'))
        
        workspace = db_operations.get_workspace_by_id(workspace_id)
        channels = db_operations.get_workspace_channels(workspace_id)
        is_admin = db_operations.is_workspace_admin(user_id, workspace_id)
        invitations = [] if is_admin else None
        
        if is_admin:
            invitations = db_operations.get_workspace_invitations(workspace_id)
        
    except Exception as e:
        logger.error(f"Error viewing workspace: {e}")
        flash('Error loading workspace', 'danger')
        return redirect(url_for('dashboard'))
    
    return render_template('workspace.html',
                         workspace=workspace,
                         channels=channels,
                         is_admin=is_admin,
                         invitations=invitations)


@app.route('/workspace/<int:workspace_id>/members')
@login_required
def view_members(workspace_id):
    """View all members in a workspace"""
    user_id = get_session_user()
    
    try:
        # Check if user is member
        if not db_operations.is_workspace_member(user_id, workspace_id):
            flash('You do not have access to this workspace', 'danger')
            return redirect(url_for('dashboard'))
        
        workspace = db_operations.get_workspace_by_id(workspace_id)
        members = db_operations.get_workspace_members(workspace_id)
        # ++ Pass whether the current user is an admin so the template can
        #    show/hide the "Make Admin" button appropriately.
        current_user_is_admin = db_operations.is_workspace_admin(user_id, workspace_id)
        
    except Exception as e:
        logger.error(f"Error viewing members: {e}")
        flash('Error loading members', 'danger')
        return redirect(url_for('view_workspace', workspace_id=workspace_id))
    
    return render_template('members.html',
                         workspace=workspace,
                         members=members,
                         current_user_id=user_id,
                         current_user_is_admin=current_user_is_admin)  # ++


@app.route('/workspace/<int:workspace_id>/start-dm/<int:recipient_id>', methods=['POST'])
@login_required
def start_dm(workspace_id, recipient_id):
    """Start or open a direct message channel with another user"""
    user_id = get_session_user()
    
    try:
        if not db_operations.is_workspace_member(user_id, workspace_id):
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        # Check if recipient is member
        if not db_operations.is_workspace_member(recipient_id, workspace_id):
            return jsonify({'success': False, 'message': 'User not in workspace'}), 400
        
        if user_id == recipient_id:
            return jsonify({'success': False, 'message': 'Cannot DM yourself'}), 400
        
        # Get user info for channel creation
        current_user = db_operations.get_user_by_id(user_id)
        recipient_user = db_operations.get_user_by_id(recipient_id)
        
        channel_name = db_operations.get_or_create_dm_channel(
            workspace_id,
            user_id,
            recipient_id,
            current_user['username'],
            recipient_user['username']
        )
        
        return jsonify({
            'success': True,
            'channel': channel_name,
            'workspace_id': workspace_id,
            'redirect_url': url_for('view_channel', workspace_id=workspace_id, channel_name=channel_name)
        })
    except Exception as e:
        logger.error(f"Error starting DM: {e}")
        return jsonify({'success': False, 'message': 'Error starting DM'}), 500


@app.route('/workspace/<int:workspace_id>/invite', methods=['POST'])
@login_required
def invite_to_workspace(workspace_id):
    """Invite someone to a workspace"""
    user_id = get_session_user()
    
    try:
        if not db_operations.is_workspace_admin(user_id, workspace_id):
            logger.warning(f"User {user_id} is not admin of workspace {workspace_id}")
            return jsonify({'success': False, 'message': 'You must be a workspace admin to send invites'}), 403
        
        email = sanitize_input(request.form.get('email', ''), 255)
        
        if not email or '@' not in email:
            return jsonify({'success': False, 'message': 'Invalid email format'}), 400
        
        existing_member = db_operations.get_user_by_email(email)
        if existing_member:
            is_member = db_operations.is_workspace_member(existing_member['userid'], workspace_id)
            if is_member:
                return jsonify({'success': False, 'message': 'User is already a member of this workspace'}), 400
        
        db_operations.send_workspace_invitation(user_id, workspace_id, email)
        logger.info(f"Invitation sent from user {user_id} to {email} for workspace {workspace_id}")
        
        return jsonify({'success': True, 'message': 'Invitation sent successfully!'})
    except Exception as e:
        logger.error(f"Error sending invitation: {e}", exc_info=True)
        return jsonify({'success': False, 'message': f'Error: {str(e)[:100]}'}), 500


@app.route('/workspace/<int:workspace_id>/nickname', methods=['POST'])
@login_required
def update_nickname(workspace_id):
    """Update user's nickname in workspace"""
    user_id = get_session_user()
    
    try:
        # Check if user is member
        if not db_operations.is_workspace_member(user_id, workspace_id):
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        nickname = sanitize_input(request.form.get('nickname', ''), 255)
        
        if not nickname:
            nickname = None
        
        db_operations.update_workspace_nickname(user_id, workspace_id, nickname)
        
        return jsonify({'success': True, 'message': 'Nickname updated'})
    except Exception as e:
        logger.error(f"Error updating nickname: {e}")
        return jsonify({'success': False, 'message': 'Error updating nickname'}), 500


@app.route('/workspace/<int:workspace_id>/member/<int:target_user_id>/make-admin', methods=['POST'])  # ++
@login_required
def make_admin(workspace_id, target_user_id):
    """Promote a workspace member to admin"""
    user_id = get_session_user()

    try:
        if not db_operations.is_workspace_admin(user_id, workspace_id):
            return jsonify({'success': False, 'message': 'Only admins can promote members'}), 403

        if not db_operations.is_workspace_member(target_user_id, workspace_id):
            return jsonify({'success': False, 'message': 'User is not in this workspace'}), 400

        if user_id == target_user_id:
            return jsonify({'success': False, 'message': 'You are already an admin'}), 400

        db_operations.set_workspace_admin(target_user_id, workspace_id, is_admin=True)
        return jsonify({'success': True, 'message': 'User promoted to admin'})

    except Exception as e:
        logger.error(f"Error promoting to admin: {e}")
        return jsonify({'success': False, 'message': 'Error updating role'}), 500


@app.route('/workspace/<int:workspace_id>/channel/create', methods=['GET', 'POST'])
@login_required
def create_channel(workspace_id):
    """Create a new channel"""
    user_id = get_session_user()
    
    try:
        # Check if user is member
        if not db_operations.is_workspace_member(user_id, workspace_id):
            flash('You do not have access to this workspace', 'danger')
            return redirect(url_for('dashboard'))
    except Exception as e:
        logger.error(f"Error checking membership: {e}")
        flash('Error accessing workspace', 'danger')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        name = sanitize_channel_name(request.form.get('name', ''))
        channel_type = request.form.get('type', 'public')
        description = sanitize_input(request.form.get('description', ''), 1000)
        
        if channel_type not in ['public', 'private', 'direct']:
            channel_type = 'public'
        
        if not name or len(name) < 1:
            flash('Invalid channel name', 'danger')
            return render_template('create_channel.html', workspace_id=workspace_id)
        
        try:
            db_operations.create_channel(workspace_id, name, user_id, channel_type, description)
            
            # Add creator to channel
            db_operations.add_channel_membership(user_id, workspace_id, name, user_id)
            
            flash('Channel created successfully!', 'success')
            return redirect(url_for('view_channel', workspace_id=workspace_id, channel_name=name))
        except Exception as e:
            logger.error(f"Error creating channel: {e}")
            flash('Error creating channel', 'danger')
    
    return render_template('create_channel.html', workspace_id=workspace_id)


@app.route('/workspace/<int:workspace_id>/channel/<channel_name>/invite', methods=['POST'])  # ++
@login_required
def invite_to_channel(workspace_id, channel_name):
    """Invite a workspace member to a private channel"""
    user_id = get_session_user()

    try:
        channel = db_operations.get_channel(workspace_id, channel_name)
        if not channel or channel['channeltype'] != 'private':
            return jsonify({'success': False, 'message': 'Channel not found or not private'}), 400

        if not db_operations.is_channel_member(user_id, workspace_id, channel_name):
            return jsonify({'success': False, 'message': 'You are not a member of this channel'}), 403

        invitee_id = request.form.get('user_id', type=int)
        if not invitee_id:
            return jsonify({'success': False, 'message': 'Invalid user ID'}), 400

        if not db_operations.is_workspace_member(invitee_id, workspace_id):
            return jsonify({'success': False, 'message': 'User is not in this workspace'}), 400

        db_operations.add_channel_membership(invitee_id, workspace_id, channel_name, user_id)
        return jsonify({'success': True, 'message': 'User added to channel'})

    except Exception as e:
        logger.error(f"Error inviting to channel: {e}")
        return jsonify({'success': False, 'message': 'Error inviting user'}), 500


@app.route('/workspace/<int:workspace_id>/channel/<channel_name>')
@login_required
def view_channel(workspace_id, channel_name):
    """View a channel and its messages"""
    user_id = get_session_user()
    
    try:
        if not db_operations.is_channel_member(user_id, workspace_id, channel_name):
            flash('You do not have access to this channel', 'danger')
            return redirect(url_for('view_workspace', workspace_id=workspace_id))
        
        channel = db_operations.get_channel(workspace_id, channel_name)
        channel_members = db_operations.get_channel_members(workspace_id, channel_name)
        
        page = request.args.get('page', 1, type=int)
        offset, limit = get_pagination(page, per_page=50)
        messages = db_operations.get_channel_messages(workspace_id, channel_name, limit, offset)
        
        for msg in messages:
            msg['timestampcreated'] = format_timestamp(msg['timestampcreated'])

        # For private channels, build list of workspace members not yet in this channel
        invitable_members = []
        if channel and channel['channeltype'] == 'private':
            invitable_members = db_operations.get_invitable_members(
                workspace_id, channel_name
            )
        
    except Exception as e:
        logger.error(f"Error viewing channel: {e}")
        flash('Error loading channel', 'danger')
        return redirect(url_for('view_workspace', workspace_id=workspace_id))
    
    return render_template('channel.html',
                         workspace_id=workspace_id,
                         channel=channel,
                         channel_members=channel_members,
                         messages=messages,
                         username=session.get('username'),
                         invitable_members=invitable_members)


@app.route('/workspace/<int:workspace_id>/channel/<channel_name>/message', methods=['POST'])
@login_required
def post_message(workspace_id, channel_name):
    """Post a message to a channel"""
    user_id = get_session_user()
    
    try:
        # Check if user is member of channel
        if not db_operations.is_channel_member(user_id, workspace_id, channel_name):
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        body = sanitize_message_body(request.form.get('body', ''))
        
        if not body:
            return jsonify({'success': False, 'message': 'Message cannot be empty'}), 400
        
        db_operations.post_message(workspace_id, channel_name, user_id, body)
        
        return jsonify({
            'success': True,
            'message': 'Message posted successfully'
        })
    except Exception as e:
        logger.error(f"Error posting message: {e}")
        return jsonify({'success': False, 'message': 'Error posting message'}), 500


#Search Routes

@app.route('/search')
@login_required
def search():
    """Search messages"""
    user_id = get_session_user()
    keyword = sanitize_input(request.args.get('q', ''), 100)
    
    results = []
    if keyword:
        try:
            results = db_operations.search_messages(user_id, keyword, limit=100)
            
            # Format for display
            for result in results:
                result['timestampcreated'] = format_timestamp(result['timestampcreated'])
        except Exception as e:
            logger.error(f"Error searching messages: {e}")
            flash('Error searching messages', 'danger')
    
    return render_template('search_results.html',
                         keyword=keyword,
                         results=results)


@app.route('/api/user')
@login_required
def api_user():
    """Get current user info"""
    user_id = get_session_user()
    
    try:
        user = db_operations.get_user_by_id(user_id)
        return jsonify({
            'success': True,
            'user': {
                'user_id': user['userid'],
                'email': user['email'],
                'username': user['username']
            }
        })
    except Exception as e:
        logger.error(f"Error fetching user: {e}")
        return jsonify({'success': False, 'message': 'Error fetching user'}), 500


@app.route('/api/workspace/<int:workspace_id>/members')
@login_required
def api_workspace_members(workspace_id):
    """Get workspace members (admin only)"""
    user_id = get_session_user()
    
    try:
        if not db_operations.is_workspace_admin(user_id, workspace_id):
            return jsonify({'success': False, 'message': 'Access denied'}), 403
        
        query = """
        SELECT U.UserID, U.Email, U.Username, WM.Nickname, WM.IsAdmin, WM.TimestampJoined
        FROM WorkspaceMembership WM
        JOIN "User" U ON WM.UserID = U.UserID
        WHERE WM.WorkspaceID = %s AND WM.TimestampJoined IS NOT NULL
        ORDER BY WM.TimestampJoined DESC
        """
        
        from database import Database
        members = Database.execute_query(query, (workspace_id,))
        
        return jsonify({
            'success': True,
            'members': members
        })
    except Exception as e:
        logger.error(f"Error fetching members: {e}")
        return jsonify({'success': False, 'message': 'Error fetching members'}), 500


if __name__ == '__main__':
    try:
        app.run(
            host='127.0.0.1',
            port=5000,
            debug=app.config['DEBUG']
        )
    finally:
        Database.close_all()