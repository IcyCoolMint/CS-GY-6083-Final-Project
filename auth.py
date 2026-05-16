from werkzeug.security import generate_password_hash, check_password_hash
import re
from database import get_user_by_email, get_user_by_username, create_user

class AuthError(Exception):
    """Custom exception for authentication errors"""
    pass


def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_username(username):
    """Validate username format (alphanumeric, underscore, dash)"""
    if len(username) < 3 or len(username) > 50:
        return False
    pattern = r'^[a-zA-Z0-9_-]+$'
    return re.match(pattern, username) is not None


def validate_password(password):
    """
    Validate password strength
    - At least 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain at least one uppercase letter"
    
    if not re.search(r'[a-z]', password):
        return False, "Password must contain at least one lowercase letter"
    
    if not re.search(r'[0-9]', password):
        return False, "Password must contain at least one digit"
    
    return True, ""


def register_user(email, username, password, confirm_password):
    """
    Register a new user with validation
    
    Args:
        email: User's email address
        username: Desired username
        password: Password
        confirm_password: Confirmation of password
    
    Returns:
        user_id if successful
    
    Raises:
        AuthError if validation fails
    """
    
    if not email or not validate_email(email):
        raise AuthError("Invalid email format")
    
    existing_user = get_user_by_email(email)
    if existing_user:
        raise AuthError("Email already registered")
    
    if not username or not validate_username(username):
        raise AuthError("Username must be 3-50 characters, alphanumeric with underscore or dash only")
    
    existing_user = get_user_by_username(username)
    if existing_user:
        raise AuthError("Username already taken")
    
    # Validate password
    if not password:
        raise AuthError("Password is required")
    
    if password != confirm_password:
        raise AuthError("Passwords do not match")
    
    valid, message = validate_password(password)
    if not valid:
        raise AuthError(message)
    
    password_hash = generate_password_hash(password, method='pbkdf2:sha256')
    
    try:
        user_id = create_user(email, username, password_hash)
        return user_id
    except Exception as e:
        raise AuthError(f"Failed to create user: {str(e)}")


def login_user(email, password):
    """
    Authenticate user with email and password
    
    Args:
        email: User's email
        password: User's password
    
    Returns:
        User dict if successful
    
    Raises:
        AuthError if authentication fails
    """
    
    if not email or not password:
        raise AuthError("Email and password are required")
    
    user = get_user_by_email(email)
    
    if not user or not check_password_hash(user['password'], password):
        raise AuthError("Invalid email or password")
    
    return {
        'user_id': user['userid'],
        'email': user['email'],
        'username': user['username'],
        'timestamp_created': user['timestampcreated']
    }


def hash_password(password):
    """Hash a password"""
    return generate_password_hash(password, method='pbkdf2:sha256')


def check_password(password_hash, password):
    """Check if password matches hash"""
    return check_password_hash(password_hash, password)