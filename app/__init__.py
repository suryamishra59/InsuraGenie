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
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.abspath("InsuraGenie.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'a-super-secret-key')

# Initialize extensions
db.init_app(app)
bcrypt.init_app(app)
jwt = JWTManager(app)

# Initialize database
init_db(app)

# Import the routes from the different modules
from app import main
from app.chat import chat_bp

# Register the blueprints for each feature
app.register_blueprint(auth_bp, url_prefix='/auth')
app.register_blueprint(chat_bp, url_prefix='/api')
