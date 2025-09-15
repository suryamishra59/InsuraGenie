"""
Database initialization for InsuraGenie JSON database system
Initializes the JSON database and provides utility functions
"""

import os
import logging
from app.json_db import db
from app.models import get_db_stats

logger = logging.getLogger('insuragenie.database')


def init_db(app=None):
    """Initialize the JSON database system."""
    try:
        # The database is automatically initialized when the JSONDatabase instance is created
        # Check if database file exists and has data
        db_path = db.db_path
        
        if os.path.exists(db_path):
            stats = get_db_stats()
            logger.info(f"JSON database initialized successfully at: {db_path}")
            logger.info(f"Database contains {stats['total_records']} records across {stats['total_tables']} tables")
            
            # Log table counts
            for table, count in stats['table_counts'].items():
                logger.info(f"  {table}: {count} records")
                
            print(f"JSON Database initialized successfully!")
            print(f"Database file: {db_path}")
            print(f"Total records: {stats['total_records']}")
            
        else:
            logger.warning(f"Database file not found: {db_path}")
            print(f"Warning: Database file not found at {db_path}")
            print("The database will be created when the first operation occurs.")
            
        return True
        
    except Exception as e:
        logger.error(f"Failed to initialize JSON database: {e}")
        print(f"Error initializing database: {e}")
        return False


def create_backup():
    """Create a backup of the current database."""
    try:
        from datetime import datetime
        backup_filename = f"database_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        backup_path = os.path.join(os.path.dirname(db.db_path), backup_filename)
        
        db.backup_database(backup_path)
        logger.info(f"Database backup created: {backup_path}")
        return backup_path
        
    except Exception as e:
        logger.error(f"Failed to create database backup: {e}")
        raise


def restore_backup(backup_path: str):
    """Restore database from a backup file."""
    try:
        if not os.path.exists(backup_path):
            raise FileNotFoundError(f"Backup file not found: {backup_path}")
        
        db.restore_database(backup_path)
        logger.info(f"Database restored from backup: {backup_path}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to restore database backup: {e}")
        raise


def get_database_info():
    """Get comprehensive database information."""
    try:
        stats = get_db_stats()
        
        info = {
            'database_type': 'JSON',
            'database_path': db.db_path,
            'database_exists': os.path.exists(db.db_path),
            'database_size_bytes': os.path.getsize(db.db_path) if os.path.exists(db.db_path) else 0,
            'statistics': stats
        }
        
        return info
        
    except Exception as e:
        logger.error(f"Failed to get database info: {e}")
        return {'error': str(e)}


def validate_database():
    """Validate database integrity and structure."""
    try:
        stats = get_db_stats()
        
        required_tables = ['users', 'policies', 'claims', 'documents', 'sessions', 
                          'conversation_history', 'llm_logs']
        
        validation_results = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        # Check if all required tables exist
        for table in required_tables:
            if table not in stats['table_counts']:
                validation_results['errors'].append(f"Missing required table: {table}")
                validation_results['valid'] = False
            elif stats['table_counts'][table] == 0:
                validation_results['warnings'].append(f"Table {table} is empty")
        
        # Check metadata
        if 'metadata' not in stats or not stats['metadata']:
            validation_results['warnings'].append("Missing metadata section")
        
        logger.info(f"Database validation completed. Valid: {validation_results['valid']}")
        
        return validation_results
        
    except Exception as e:
        logger.error(f"Database validation failed: {e}")
        return {
            'valid': False,
            'errors': [f"Validation error: {str(e)}"],
            'warnings': []
        }


def cleanup_database():
    """Clean up expired sessions and optimize database."""
    try:
        from app.models import Session
        
        # Clean up expired sessions
        Session.cleanup_expired_sessions()
        
        logger.info("Database cleanup completed")
        return True
        
    except Exception as e:
        logger.error(f"Database cleanup failed: {e}")
        return False


# Legacy compatibility functions (for existing code that might call these)
def create_all():
    """Legacy function for SQLAlchemy compatibility."""
    logger.warning("create_all() called - this is a legacy function, JSON DB is always ready")
    return True


def drop_all():
    """Legacy function for SQLAlchemy compatibility."""
    logger.warning("drop_all() called - this would delete the entire JSON database file")
    # For safety, we don't actually delete the database file
    return False
