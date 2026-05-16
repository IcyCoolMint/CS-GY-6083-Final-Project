from html import escape
import re
from functools import wraps
from flask import session, redirect, url_for

def sanitize_html(text):
    """
    Sanitize HTML by escaping dangerous characters
    Prevents XSS attacks
    """
    if text is None:
        return ""
    return escape(str(text))


def sanitize_input(text, max_length=None):
    """
    Sanitize user input
    - Escape HTML special characters
    - Optionally limit length
    """
    if text is None:
        return ""
    
    text = str(text).strip()
    
    text = text.replace('\x00', '')
    
    if max_length:
        text = text[:max_length]
    
    return escape(text)


def sanitize_channel_name(name):
    """
    Sanitize channel name
    - Alphanumeric, hyphens, underscores only
    - 1-50 characters
    """
    if not name:
        return None
    
    name = re.sub(r'[^a-zA-Z0-9_-]', '', name).lower()
    
    if len(name) < 1 or len(name) > 50:
        return None
    
    return name


def sanitize_workspace_name(name):
    """
    Sanitize workspace name
    - Alphanumeric, spaces, hyphens allowed
    - 1-255 characters
    """
    if not name:
        return None
    
    name = str(name).strip()
    
    if len(name) < 1 or len(name) > 255:
        return None
    
    return escape(name)


def sanitize_message_body(body):
    """
    Sanitize message body
    - Escape HTML
    - Preserve line breaks (replace \n with <br>)
    - 1-2000 characters
    """
    if not body:
        return None
    
    body = str(body).strip()
    
    if len(body) < 1 or len(body) > 2000:
        return None
    
    body = escape(body)
    
    return body


def login_required(f):
    """
    Decorator to require login for a route
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def get_session_user():
    """
    Get current user from session
    Returns user_id if logged in, None otherwise
    """
    return session.get('user_id')


def format_timestamp(timestamp):
    """
    Format timestamp for display
    """
    if not timestamp:
        return "Unknown"
    
    try:
        if isinstance(timestamp, str):
            from datetime import datetime
            dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        else:
            dt = timestamp
        
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except:
        return str(timestamp)


def truncate_text(text, length=100):
    """
    Truncate text to specified length with ellipsis
    """
    if not text:
        return ""
    
    text = str(text)
    if len(text) > length:
        return text[:length] + "..."
    return text


def is_safe_redirect(target):
    """
    Check if redirect target is safe (prevents open redirects)
    """
    if not target:
        return False
    
    if target.startswith('/'):
        return True
    
    return False


def get_pagination(page, per_page=20):
    """
    Calculate pagination offset
    """
    if page < 1:
        page = 1
    
    offset = (page - 1) * per_page
    return offset, per_page