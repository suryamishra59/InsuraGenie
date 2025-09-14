from app.models import db


def init_db(app):
    """Initialize the database and create all tables."""
    with app.app_context():
        # Create all tables
        db.create_all()
        print(f"Database initialized at: {app.config['SQLALCHEMY_DATABASE_URI']}")
