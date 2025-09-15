"""
InsuraGenie Flask Application Initialization
Main application factory with JSON database integration
"""

from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv
import os
from app.database import init_db
from flask_jwt_extended import JWTManager
from app.auth import auth_bp
from app.logging_config import setup_logging
from werkzeug.security import generate_password_hash

# Load environment variables from .env file
load_dotenv()

# Initialize logging system
app_logger, log_file = setup_logging()

# Initialize the Flask application
app = Flask(__name__)

# Configure CORS - Allow requests from React frontend
CORS(app, 
     origins=[
         "http://localhost:3000",  # React development server
         "http://127.0.0.1:3000",
         "http://172.17.16.1:3000"  # Network access
     ],
     methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
     allow_headers=["Content-Type", "Authorization"],
     supports_credentials=True
)

# Log Flask app initialization
app_logger.info("Initializing InsuraGenie Flask application with JSON database...")

# Configuration
app.config['GROQ_API_KEY'] = os.getenv('GROQ_API_KEY')
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# JWT Configuration
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = 86400  # 24 hours
app.config['JWT_ALGORITHM'] = 'HS256'

app_logger.info("Application configuration loaded")

# Initialize JWT
jwt = JWTManager(app)

app_logger.info("JWT manager initialized")

# Initialize JSON database
database_initialized = init_db(app)
if database_initialized:
    app_logger.info("JSON database initialized successfully")
else:
    app_logger.error("Failed to initialize JSON database")

# Import blueprints
from app import main
from app.chat import chat_bp
from app.documents import document_bp

# Register the blueprints for each feature
app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(chat_bp, url_prefix='/api')
app.register_blueprint(document_bp, url_prefix='/api/documents')

app_logger.info("All blueprints registered successfully")
app_logger.info(f"Application initialization complete. Log file: {log_file}")

# Add CORS preflight handler for all routes
@app.before_request
def handle_preflight():
    from flask import request
    if request.method == "OPTIONS":
        from flask import make_response
        response = make_response()
        response.headers.add("Access-Control-Allow-Origin", "*")
        response.headers.add('Access-Control-Allow-Headers', "*")
        response.headers.add('Access-Control-Allow-Methods', "*")
        return response

# JWT error handlers
@jwt.expired_token_loader
def expired_token_callback(jwt_header, jwt_payload):
    app_logger.warning("Expired JWT token access attempted")
    return {'error': 'Token has expired'}, 401

@jwt.invalid_token_loader
def invalid_token_callback(error):
    app_logger.warning(f"Invalid JWT token access attempted: {error}")
    return {'error': 'Invalid token'}, 401

@jwt.unauthorized_loader
def missing_token_callback(error):
    app_logger.warning(f"Missing JWT token access attempted: {error}")
    return {'error': 'Authorization token is required'}, 401

# Test database connection on startup
try:
    from app.models import get_db_stats
    stats = get_db_stats()
    app_logger.info(f"Database connection test successful. Total records: {stats.get('total_records', 0)}")
    
    # Test a simple tool query to verify everything is working
    if __name__ == "__main__":
        from app.tools import get_policy_info
        test_result = get_policy_info("1")
        app_logger.info(f"Tool test result: {type(test_result)} with {len(str(test_result))} characters")
        
except Exception as e:
    app_logger.error(f"Database connection test failed: {e}")

# Health check endpoint
@app.route('/health')
def health_check():
    """Health check endpoint for monitoring"""
    try:
        from app.models import get_db_stats
        stats = get_db_stats()
        
        return {
            'status': 'healthy',
            'database': 'connected',
            'records': stats.get('total_records', 0),
            'tables': stats.get('total_tables', 0)
        }, 200
        
    except Exception as e:
        app_logger.error(f"Health check failed: {e}")
        return {
            'status': 'unhealthy',
            'error': str(e)
        }, 500
