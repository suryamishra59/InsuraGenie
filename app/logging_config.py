import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler

def setup_logging():
    """
    Set up logging configuration for the InsuraGenie application.
    Creates a single log file with rotating file handler.
    """
    # Create logs directory if it doesn't exist
    log_dir = "logs"
    os.makedirs(log_dir, exist_ok=True)
    
    # Generate log filename with timestamp for this application instance
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_filename = os.path.join(log_dir, f"insuragenie_{timestamp}.log")
    
    # Configure logging format
    log_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(funcName)s() - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Set up root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # Clear any existing handlers
    root_logger.handlers.clear()
    
    # Create rotating file handler (10MB max, keep 5 backup files)
    file_handler = RotatingFileHandler(
        log_filename, 
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5
    )
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(log_format)
    
    # Create console handler for development
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)  # Only warnings and errors to console
    console_handler.setFormatter(log_format)
    
    # Add handlers to root logger
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    
    # Create application-specific logger
    app_logger = logging.getLogger('insuragenie')
    app_logger.setLevel(logging.DEBUG)
    
    # Log the startup message
    app_logger.info("="*50)
    app_logger.info("InsuraGenie Application Started")
    app_logger.info(f"Log file: {log_filename}")
    app_logger.info("="*50)
    
    return app_logger, log_filename

def log_request_response(endpoint, method, user_id=None, request_data=None, response_data=None, status_code=None, error=None):
    """
    Log API request and response details.
    """
    logger = logging.getLogger('insuragenie.api')
    
    log_data = {
        'endpoint': endpoint,
        'method': method,
        'user_id': user_id,
        'status_code': status_code
    }
    
    if request_data:
        log_data['request_size'] = len(str(request_data))
    
    if response_data:
        log_data['response_size'] = len(str(response_data))
    
    if error:
        logger.error(f"API Error - {log_data} - Error: {error}")
    else:
        logger.info(f"API Request - {log_data}")

def log_database_operation(operation, table, record_id=None, user_id=None, error=None, details=None):
    """
    Log database operations.
    """
    logger = logging.getLogger('insuragenie.database')
    
    if error:
        logger.error(f"DB Error - Operation: {operation}, Table: {table}, ID: {record_id}, User: {user_id}, Error: {error}")
    else:
        logger.info(f"DB Operation - {operation} on {table}, ID: {record_id}, User: {user_id}, Details: {details}")

def log_auth_event(event_type, username=None, user_id=None, success=True, error=None):
    """
    Log authentication events.
    """
    logger = logging.getLogger('insuragenie.auth')
    
    if error:
        logger.warning(f"Auth Failed - {event_type}, User: {username}, Error: {error}")
    else:
        logger.info(f"Auth Success - {event_type}, User: {username}, ID: {user_id}")

def log_llm_interaction(user_id, query, response, model, cost=None, error=None):
    """
    Log LLM interactions.
    """
    logger = logging.getLogger('insuragenie.llm')
    
    if error:
        logger.error(f"LLM Error - User: {user_id}, Query: {query[:100]}..., Error: {error}")
    else:
        logger.info(f"LLM Request - User: {user_id}, Model: {model}, Query Length: {len(query)}, Response Length: {len(response)}, Cost: {cost}")

def log_document_operation(operation, filename, user_id, file_size=None, error=None):
    """
    Log document upload/processing operations.
    """
    logger = logging.getLogger('insuragenie.documents')
    
    if error:
        logger.error(f"Document Error - {operation}, File: {filename}, User: {user_id}, Error: {error}")
    else:
        logger.info(f"Document Success - {operation}, File: {filename}, User: {user_id}, Size: {file_size}")
