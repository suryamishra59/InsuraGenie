"""
Authentication module for InsuraGenie
Handles user registration, login, and session management using JSON database
"""

from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from datetime import datetime, timedelta, timezone
import secrets
from app.models import User, Session
from app.logging_config import log_auth_event, log_database_operation
import logging

auth_bp = Blueprint('auth', __name__)
logger = logging.getLogger('insuragenie.auth')


@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.get_json()
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')

        logger.info(f"Registration attempt for username: {username}, email: {email}")

        # Validation
        if not username or not email or not password:
            logger.warning(f"Registration failed - missing credentials for username: {username}")
            return jsonify({'error': 'Username, email and password are required'}), 400

        # Check if username already exists
        existing_user_by_username = User.get_by_username(username)
        if existing_user_by_username:
            logger.warning(f"Registration failed - username already exists: {username}")
            log_auth_event('registration', username=username, success=False, error='Username already exists')
            return jsonify({'error': 'Username already exists'}), 400

        # Check if email already exists
        existing_user_by_email = User.get_by_email(email)
        if existing_user_by_email:
            logger.warning(f"Registration failed - email already exists: {email}")
            log_auth_event('registration', username=username, success=False, error='Email already exists')
            return jsonify({'error': 'Email already exists'}), 400

        # Create new user with profile info if provided
        profile = data.get('profile', {})
        new_user = User.create_user(username, email, password, profile)

        log_database_operation('INSERT', 'User', record_id=new_user['id'])
        log_auth_event('registration', username=username, user_id=new_user['id'], success=True)

        logger.info(f"User registered successfully: {username} (ID: {new_user['id']})")

        return jsonify({
            'message': 'User registered successfully',
            'user': User.to_safe_dict(new_user)
        }), 201

    except Exception as e:
        logger.error(f"Registration error for username {username}: {str(e)}")
        log_database_operation('INSERT', 'User', error=str(e))
        log_auth_event('registration', username=username, success=False, error=str(e))
        return jsonify({'error': 'Registration failed'}), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """Login user and create session"""
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')

        logger.info(f"Login attempt for username: {username}")

        # Get user by username
        user = User.get_by_username(username)

        if user and User.check_password(user, password):
            # Create JWT token
            access_token = create_access_token(identity=str(user['id']))

            # Create session record
            session_token = secrets.token_urlsafe(32)
            expires_at = (datetime.now(timezone.utc) + timedelta(hours=8)).isoformat()

            ip_address = request.environ.get('HTTP_X_FORWARDED_FOR', request.environ.get('REMOTE_ADDR'))
            user_agent = request.environ.get('HTTP_USER_AGENT', '')

            # Deactivate any existing active sessions
            existing_session = Session.get_active_session(user['id'])
            if existing_session:
                Session.deactivate_session(existing_session['id'])

            # Create new session
            session = Session.create_session(
                user['id'],
                session_token,
                expires_at,
                ip_address,
                user_agent
            )

            log_auth_event('login', username=username, user_id=user['id'], success=True)
            logger.info(f"Login successful for user: {username} (ID: {user['id']})")

            return jsonify({
                'access_token': access_token,
                'user': User.to_safe_dict(user),
                'session_id': session['id']
            }), 200

        logger.warning(f"Login failed - invalid credentials for username: {username}")
        log_auth_event('login', username=username, success=False, error='Invalid credentials')
        return jsonify({'error': 'Invalid credentials'}), 401

    except Exception as e:
        logger.error(f"Login error for username {username}: {str(e)}")
        log_auth_event('login', username=username, success=False, error=str(e))
        return jsonify({'error': 'Login failed'}), 500


@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout user and deactivate session"""
    try:
        user_id = int(get_jwt_identity())

        # Get and deactivate active session
        active_session = Session.get_active_session(user_id)
        if active_session:
            Session.deactivate_session(active_session['id'])
            logger.info(f"Session deactivated for user ID: {user_id}")

        log_auth_event('logout', user_id=user_id, success=True)
        return jsonify({'message': 'Logged out successfully'}), 200

    except Exception as e:
        logger.error(f"Logout error for user: {str(e)}")
        log_auth_event('logout', success=False, error=str(e))
        return jsonify({'error': 'Logout failed'}), 500


@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Get user profile information"""
    try:
        user_id = int(get_jwt_identity())
        user = User.get_by_id(user_id)

        if not user:
            return jsonify({'error': 'User not found'}), 404

        return jsonify({'user': User.to_safe_dict(user)}), 200

    except Exception as e:
        logger.error(f"Profile retrieval error: {str(e)}")
        return jsonify({'error': 'Profile retrieval failed'}), 500


@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update user profile information"""
    try:
        user_id = int(get_jwt_identity())
        data = request.get_json()

        # Extract allowed profile fields
        allowed_fields = ['email', 'profile']
        update_data = {k: v for k, v in data.items() if k in allowed_fields}

        if not update_data:
            return jsonify({'error': 'No valid fields to update'}), 400

        # Check if email is being changed and if it already exists
        if 'email' in update_data:
            existing_user = User.get_by_email(update_data['email'])
            if existing_user and existing_user['id'] != user_id:
                return jsonify({'error': 'Email already in use'}), 400

        # Update user
        updated_user = User.update(user_id, update_data)
        if not updated_user:
            return jsonify({'error': 'User not found'}), 404

        log_database_operation('UPDATE', 'User', record_id=user_id)
        logger.info(f"Profile updated for user ID: {user_id}")

        return jsonify({
            'message': 'Profile updated successfully',
            'user': User.to_safe_dict(updated_user)
        }), 200

    except Exception as e:
        logger.error(f"Profile update error: {str(e)}")
        log_database_operation('UPDATE', 'User', record_id=user_id, error=str(e))
        return jsonify({'error': 'Profile update failed'}), 500


@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """Change user password"""
    try:
        user_id = int(get_jwt_identity())
        data = request.get_json()

        current_password = data.get('current_password')
        new_password = data.get('new_password')

        if not current_password or not new_password:
            return jsonify({'error': 'Current and new passwords are required'}), 400

        # Get user and verify current password
        user = User.get_by_id(user_id)
        if not user or not User.check_password(user, current_password):
            return jsonify({'error': 'Invalid current password'}), 401

        # Update password
        password_hash = generate_password_hash(new_password)
        updated_user = User.update(user_id, {'password_hash': password_hash})

        if updated_user:
            log_database_operation('UPDATE', 'User', record_id=user_id)
            log_auth_event('password_change', user_id=user_id, success=True)
            logger.info(f"Password changed for user ID: {user_id}")

            # Deactivate all sessions to force re-login
            Session.cleanup_expired_sessions()
            active_session = Session.get_active_session(user_id)
            if active_session:
                Session.deactivate_session(active_session['id'])

            return jsonify({'message': 'Password changed successfully'}), 200
        else:
            return jsonify({'error': 'Password change failed'}), 500

    except Exception as e:
        logger.error(f"Password change error: {str(e)}")
        log_auth_event('password_change', user_id=user_id, success=False, error=str(e))
        return jsonify({'error': 'Password change failed'}), 500


@auth_bp.route('/sessions', methods=['GET'])
@jwt_required()
def get_sessions():
    """Get user's active sessions"""
    try:
        user_id = int(get_jwt_identity())

        # Clean up expired sessions first
        Session.cleanup_expired_sessions()

        # Get all active sessions for user
        sessions = Session.get_all(filters={'user_id': user_id, 'is_active': True})

        # Remove sensitive data
        safe_sessions = []
        for session in sessions:
            safe_session = {
                'id': session['id'],
                'created_at': session['created_at'],
                'last_activity': session['last_activity'],
                'expires_at': session['expires_at'],
                'ip_address': session.get('ip_address'),
                'user_agent': session.get('user_agent', '')[:100]  # Truncate user agent
            }
            safe_sessions.append(safe_session)

        return jsonify({'sessions': safe_sessions}), 200

    except Exception as e:
        logger.error(f"Sessions retrieval error: {str(e)}")
        return jsonify({'error': 'Sessions retrieval failed'}), 500
