from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from werkzeug.security import generate_password_hash, check_password_hash
from .json_db import db


class BaseModel:
    
    @classmethod
    def create(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        return db.create(cls.table_name, data)
    
    @classmethod
    def get_by_id(cls, record_id: int) -> Optional[Dict[str, Any]]:
        return db.read(cls.table_name, record_id)
    
    @classmethod
    def get_all(cls, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        return db.read(cls.table_name, filters=filters) or []
    
    @classmethod
    def update(cls, record_id: int, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        return db.update(cls.table_name, record_id, data)
    
    @classmethod
    def delete(cls, record_id: int) -> bool:
        return db.delete(cls.table_name, record_id)
    
    @classmethod
    def search(cls, search_term: str, fields: List[str]) -> List[Dict[str, Any]]:
        return db.search(cls.table_name, search_term, fields)


class User(BaseModel):
    table_name = 'users'
    
    @classmethod
    def get_by_username(cls, username: str) -> Optional[Dict[str, Any]]:
        return db.get_user_by_username(username)
    
    @classmethod
    def get_by_email(cls, email: str) -> Optional[Dict[str, Any]]:
        return db.get_user_by_email(email)
    
    @classmethod
    def create_user(cls, username: str, email: str, password: str, profile: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        user_data = {
            'username': username,
            'email': email,
            'password_hash': generate_password_hash(password),
            'is_active': True,
            'profile': profile or {}
        }
        return cls.create(user_data)
    
    @classmethod
    def check_password(cls, user: Dict[str, Any], password: str) -> bool:
        return check_password_hash(user.get('password_hash', ''), password)
    
    @classmethod
    def get_user_policies(cls, user_id: int) -> List[Dict[str, Any]]:
        return db.get_user_policies(user_id)
    
    @classmethod
    def get_user_claims(cls, user_id: int) -> List[Dict[str, Any]]:
        return db.get_user_claims(user_id)
    
    @classmethod
    def to_safe_dict(cls, user: Dict[str, Any]) -> Dict[str, Any]:
        safe_user = user.copy()
        safe_user.pop('password_hash', None)
        return safe_user


class Policy(BaseModel):
    table_name = 'policies'
    
    @classmethod
    def get_by_policy_id(cls, policy_id: str) -> Optional[Dict[str, Any]]:
        return db.get_policy_by_policy_id(policy_id)
    
    @classmethod
    def get_policies_by_customer(cls, customer_id: int) -> List[Dict[str, Any]]:
        return db.get_user_policies(customer_id)
    
    @classmethod
    def get_policy_claims(cls, policy_id: str) -> List[Dict[str, Any]]:
        return db.get_policy_claims(policy_id)
    
    @classmethod
    def create_policy(cls, policy_data: Dict[str, Any]) -> Dict[str, Any]:
        required_fields = ['policy_id', 'customer_id', 'customer_name', 'policy_type', 
                         'coverage_amount', 'premium', 'start_date', 'end_date']
        
        for field in required_fields:
            if field not in policy_data:
                raise ValueError(f"Missing required field: {field}")
        
        # Set defaults
        policy_data.setdefault('status', 'Active')
        policy_data.setdefault('deductible', 0.0)
        
        return cls.create(policy_data)


class Claim(BaseModel):
    table_name = 'claims'
    
    @classmethod
    def get_by_claim_id(cls, claim_id: str) -> Optional[Dict[str, Any]]:
        return db.get_claim_by_claim_id(claim_id)
    
    @classmethod
    def get_claims_by_customer(cls, customer_id: int) -> List[Dict[str, Any]]:
        return db.get_user_claims(customer_id)
    
    @classmethod
    def get_claims_by_policy(cls, policy_id: str) -> List[Dict[str, Any]]:
        return db.get_policy_claims(policy_id)
    
    @classmethod
    def create_claim(cls, claim_data: Dict[str, Any]) -> Dict[str, Any]:
        required_fields = ['claim_id', 'policy_id', 'customer_id', 'claim_type', 
                         'description', 'amount_claimed']
        
        for field in required_fields:
            if field not in claim_data:
                raise ValueError(f"Missing required field: {field}")
        
        # Set defaults
        claim_data.setdefault('status', 'Pending')
        claim_data.setdefault('date_filed', datetime.now(timezone.utc).isoformat())
        
        return cls.create(claim_data)
    
    @classmethod
    def update_claim_status(cls, claim_id: int, status: str, amount_approved: Optional[float] = None, 
                          adjuster: Optional[str] = None) -> Optional[Dict[str, Any]]:
        update_data = {
            'status': status,
            'date_processed': datetime.now(timezone.utc).isoformat()
        }
        
        if amount_approved is not None:
            update_data['amount_approved'] = amount_approved
        
        if adjuster:
            update_data['adjuster'] = adjuster
        
        return cls.update(claim_id, update_data)


class Document(BaseModel):
    table_name = 'documents'
    
    @classmethod
    def get_documents_by_policy(cls, policy_id: str) -> List[Dict[str, Any]]:
        return db.get_documents_by_policy(policy_id)
    
    @classmethod
    def get_documents_by_claim(cls, claim_id: str) -> List[Dict[str, Any]]:
        return db.get_documents_by_claim(claim_id)
    
    @classmethod
    def create_document(cls, document_data: Dict[str, Any]) -> Dict[str, Any]:
        required_fields = ['filename', 'original_filename', 'file_path', 'uploaded_by']
        
        for field in required_fields:
            if field not in document_data:
                raise ValueError(f"Missing required field: {field}")
        
        # Set defaults
        document_data.setdefault('upload_date', datetime.now(timezone.utc).isoformat())
        
        return cls.create(document_data)


class Session(BaseModel):
    table_name = 'sessions'
    
    @classmethod
    def get_by_token(cls, session_token: str) -> Optional[Dict[str, Any]]:
        return db.get_session_by_token(session_token)
    
    @classmethod
    def get_active_session(cls, user_id: int) -> Optional[Dict[str, Any]]:
        return db.get_active_session(user_id)
    
    @classmethod
    def create_session(cls, user_id: int, session_token: str, expires_at: str, 
                      ip_address: Optional[str] = None, user_agent: Optional[str] = None) -> Dict[str, Any]:
        session_data = {
            'user_id': user_id,
            'session_token': session_token,
            'expires_at': expires_at,
            'is_active': True,
            'last_activity': datetime.now(timezone.utc).isoformat(),
            'ip_address': ip_address,
            'user_agent': user_agent
        }
        return cls.create(session_data)
    
    @classmethod
    def update_last_activity(cls, session_id: int) -> Optional[Dict[str, Any]]:
        return cls.update(session_id, {
            'last_activity': datetime.now(timezone.utc).isoformat()
        })
    
    @classmethod
    def deactivate_session(cls, session_id: int) -> Optional[Dict[str, Any]]:
        return cls.update(session_id, {'is_active': False})
    
    @classmethod
    def cleanup_expired_sessions(cls):
        db.cleanup_expired_sessions()


class ConversationHistory(BaseModel):
    table_name = 'conversation_history'
    
    @classmethod
    def create_conversation(cls, session_id: int, question: str, answer: str, 
                          response_time_ms: Optional[int] = None) -> Dict[str, Any]:
        conversation_data = {
            'session_id': session_id,
            'question': question,
            'answer': answer,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'response_time_ms': response_time_ms
        }
        return cls.create(conversation_data)
    
    @classmethod
    def get_session_history(cls, session_id: int) -> List[Dict[str, Any]]:
        return cls.get_all(filters={'session_id': session_id})


class LLMLog(BaseModel):
    table_name = 'llm_logs'
    
    @classmethod
    def create_log(cls, session_id: int, request_payload: str, response_payload: str,
                   model_used: str, tokens_used: Optional[Dict[str, Any]] = None,
                   cost: Optional[float] = None, response_time_ms: Optional[int] = None,
                   success: bool = True, error: Optional[str] = None) -> Dict[str, Any]:
        log_data = {
            'session_id': session_id,
            'request_payload': request_payload,
            'response_payload': response_payload,
            'model_used': model_used,
            'tokens_used': tokens_used or {},
            'cost': cost,
            'response_time_ms': response_time_ms,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'success': success,
            'error': error
        }
        return cls.create(log_data)
    
    @classmethod
    def get_session_logs(cls, session_id: int) -> List[Dict[str, Any]]:
        return cls.get_all(filters={'session_id': session_id})


# Utility functions for backward compatibility
def get_db_stats() -> Dict[str, Any]:
    return db.get_database_stats()


def backup_database(backup_path: str):
    db.backup_database(backup_path)


def restore_database(backup_path: str):
    db.restore_database(backup_path)
