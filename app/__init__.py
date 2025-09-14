from app.claim_submission import claim_submission_bp
from app.knowledge_retrieval import knowledge_retrieval_bp
from app.policy_retrieval import policy_retrieval_bp
from app import main
from flask import Flask
from dotenv import load_dotenv
import os
from app.models import db
from app.database import init_db
from flask_jwt_extended import JWTManager
from app.auth import auth_bp, bcrypt

# Load environment variables from .env file
load_dotenv()

# Initialize the Flask application
app = Flask(__name__)

# Configuration
app.config['GROQ_API_KEY'] = os.getenv('GROQ_API_KEY')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///insuragenie.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'a-super-secret-key')

# Initialize extensions
db.init_app(app)
bcrypt.init_app(app)
jwt = JWTManager(app)

# Initialize database
init_db(app)

# Import the routes from the different modules

# Register the blueprints for each feature
app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(policy_retrieval_bp, url_prefix='/policy')
app.register_blueprint(knowledge_retrieval_bp, url_prefix='/knowledge')
app.register_blueprint(claim_submission_bp, url_prefix='/claim')
