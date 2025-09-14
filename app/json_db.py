"""
JSON Database Handler for InsuraGenie
Provides CRUD operations for the JSON-based database system
"""

import json
import os
import threading
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union
from copy import deepcopy


class JSONDatabase:
    """Thread-safe JSON database handler with CRUD operations"""

    def __init__(self, db_path: str = "database.json"):
        """Initialize the JSON database handler"""
        self.db_path = db_path
        self._data = {}
        self._lock = threading.RLock()
        self._load_database()

    def _load_database(self):
        """Load database from JSON file"""
        try:
            if os.path.exists(self.db_path):
                with open(self.db_path, 'r', encoding='utf-8') as f:
                    self._data = json.load(f)
            else:
                # Initialize empty database structure
                self._data = {
                    "users": [],
                    "policies": [],
                    "claims": [],
                    "documents": [],
                    "sessions": [],
                    "conversation_history": [],
                    "llm_logs": [],
                    "metadata": {
                        "version": "1.0",
                        "created_at": datetime.now(timezone.utc).isoformat(),
                        "last_updated": datetime.now(timezone.utc).isoformat(),
                        "total_records": {
                            "users": 0,
                            "policies": 0,
                            "claims": 0,
                            "documents": 0,
                            "sessions": 0,
                            "conversation_history": 0,
                            "llm_logs": 0
                        }
                    }
                }
                self._save_database()
        except Exception as e:
            raise Exception(f"Failed to load database: {str(e)}")

    def _save_database(self):
        """Save database to JSON file"""
        try:
            # Update metadata
            self._data["metadata"]["last_updated"] = datetime.now(timezone.utc).isoformat()

            # Update record counts
            for table in ["users", "policies", "claims", "documents", "sessions", "conversation_history", "llm_logs"]:
                if table in self._data:
                    self._data["metadata"]["total_records"][table] = len(self._data[table])

            with open(self.db_path, 'w', encoding='utf-8') as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            raise Exception(f"Failed to save database: {str(e)}")

    def _get_next_id(self, table: str) -> int:
        """Get the next available ID for a table"""
        if table not in self._data or not self._data[table]:
            return 1
        return max(record.get('id', 0) for record in self._data[table]) + 1

    # Generic CRUD operations
    def create(self, table: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new record in the specified table"""
        with self._lock:
            if table not in self._data:
                self._data[table] = []

            # Assign new ID if not provided
            if 'id' not in data:
                data['id'] = self._get_next_id(table)

            # Add timestamps if not provided
            if 'created_at' not in data:
                data['created_at'] = datetime.now(timezone.utc).isoformat()
            if 'updated_at' not in data:
                data['updated_at'] = datetime.now(timezone.utc).isoformat()

            self._data[table].append(deepcopy(data))
            self._save_database()
            return deepcopy(data)

    def read(self, table: str, record_id: Optional[int] = None, filters: Optional[Dict[str, Any]] = None) -> Union[Dict[str, Any], List[Dict[str, Any]], None]:
        """Read records from the specified table"""
        with self._lock:
            if table not in self._data:
                return None if record_id else []

            records = self._data[table]

            # Filter by ID if provided
            if record_id is not None:
                for record in records:
                    if record.get('id') == record_id:
                        return deepcopy(record)
                return None

            # Apply filters if provided
            if filters:
                filtered_records = []
                for record in records:
                    match = True
                    for key, value in filters.items():
                        if '.' in key:  # Handle nested fields like "profile.first_name"
                            parts = key.split('.')
                            nested_value = record
                            for part in parts:
                                if isinstance(nested_value, dict) and part in nested_value:
                                    nested_value = nested_value[part]
                                else:
                                    nested_value = None
                                    break
                            if nested_value != value:
                                match = False
                                break
                        else:
                            if record.get(key) != value:
                                match = False
                                break
                    if match:
                        filtered_records.append(record)
                return deepcopy(filtered_records)

            return deepcopy(records)

    def update(self, table: str, record_id: int, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update a record in the specified table"""
        with self._lock:
            if table not in self._data:
                return None

            for i, record in enumerate(self._data[table]):
                if record.get('id') == record_id:
                    # Update fields
                    updated_record = deepcopy(record)
                    updated_record.update(data)
                    updated_record['updated_at'] = datetime.now(timezone.utc).isoformat()

                    self._data[table][i] = updated_record
                    self._save_database()
                    return deepcopy(updated_record)

            return None

    def delete(self, table: str, record_id: int) -> bool:
        """Delete a record from the specified table"""
        with self._lock:
            if table not in self._data:
                return False

            for i, record in enumerate(self._data[table]):
                if record.get('id') == record_id:
                    del self._data[table][i]
                    self._save_database()
                    return True

            return False

    # User-specific operations
    def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Get user by username"""
        users = self.read('users', filters={'username': username})
        return users[0] if users else None

    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get user by email"""
        users = self.read('users', filters={'email': email})
        return users[0] if users else None

    def get_user_policies(self, user_id: int) -> List[Dict[str, Any]]:
        """Get all policies for a user"""
        return self.read('policies', filters={'customer_id': user_id}) or []

    def get_user_claims(self, user_id: int) -> List[Dict[str, Any]]:
        """Get all claims for a user"""
        return self.read('claims', filters={'customer_id': user_id}) or []

    # Policy-specific operations
    def get_policy_by_policy_id(self, policy_id: str) -> Optional[Dict[str, Any]]:
        """Get policy by policy ID string"""
        policies = self.read('policies', filters={'policy_id': policy_id})
        return policies[0] if policies else None

    def get_policy_claims(self, policy_id: str) -> List[Dict[str, Any]]:
        """Get all claims for a policy"""
        return self.read('claims', filters={'policy_id': policy_id}) or []

    # Claim-specific operations
    def get_claim_by_claim_id(self, claim_id: str) -> Optional[Dict[str, Any]]:
        """Get claim by claim ID string"""
        claims = self.read('claims', filters={'claim_id': claim_id})
        return claims[0] if claims else None

    # Session-specific operations
    def get_session_by_token(self, session_token: str) -> Optional[Dict[str, Any]]:
        """Get session by token"""
        sessions = self.read('sessions', filters={'session_token': session_token})
        return sessions[0] if sessions else None

    def get_active_session(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get active session for user"""
        sessions = self.read('sessions', filters={'user_id': user_id, 'is_active': True})
        return sessions[0] if sessions else None

    def cleanup_expired_sessions(self):
        """Remove expired sessions"""
        with self._lock:
            if 'sessions' not in self._data:
                return

            current_time = datetime.now(timezone.utc)
            active_sessions = []

            for session in self._data['sessions']:
                expires_at = datetime.fromisoformat(session['expires_at'].replace('Z', '+00:00'))
                if expires_at > current_time:
                    active_sessions.append(session)

            if len(active_sessions) != len(self._data['sessions']):
                self._data['sessions'] = active_sessions
                self._save_database()

    # Document-specific operations
    def get_documents_by_policy(self, policy_id: str) -> List[Dict[str, Any]]:
        """Get all documents for a policy"""
        return self.read('documents', filters={'related_policy': policy_id}) or []

    def get_documents_by_claim(self, claim_id: str) -> List[Dict[str, Any]]:
        """Get all documents for a claim"""
        return self.read('documents', filters={'related_claim': claim_id}) or []

    # Search operations
    def search(self, table: str, search_term: str, fields: List[str]) -> List[Dict[str, Any]]:
        """Search for records containing the search term in specified fields"""
        with self._lock:
            if table not in self._data:
                return []

            results = []
            search_term_lower = search_term.lower()

            for record in self._data[table]:
                for field in fields:
                    if '.' in field:  # Handle nested fields
                        parts = field.split('.')
                        nested_value = record
                        for part in parts:
                            if isinstance(nested_value, dict) and part in nested_value:
                                nested_value = nested_value[part]
                            else:
                                nested_value = None
                                break
                        if nested_value and search_term_lower in str(nested_value).lower():
                            results.append(record)
                            break
                    else:
                        if field in record and search_term_lower in str(record[field]).lower():
                            results.append(record)
                            break

            return deepcopy(results)

    # Database utility operations
    def get_table_count(self, table: str) -> int:
        """Get the number of records in a table"""
        return len(self._data.get(table, []))

    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        with self._lock:
            stats = {
                'total_tables': len([k for k in self._data.keys() if k != 'metadata']),
                'total_records': sum(len(v) if isinstance(v, list) else 0 for k, v in self._data.items() if k != 'metadata'),
                'table_counts': {}
            }

            for table, records in self._data.items():
                if table != 'metadata' and isinstance(records, list):
                    stats['table_counts'][table] = len(records)

            stats['metadata'] = self._data.get('metadata', {})
            return stats

    def backup_database(self, backup_path: str):
        """Create a backup of the database"""
        with self._lock:
            with open(backup_path, 'w', encoding='utf-8') as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)

    def restore_database(self, backup_path: str):
        """Restore database from backup"""
        with self._lock:
            with open(backup_path, 'r', encoding='utf-8') as f:
                self._data = json.load(f)
            self._save_database()


# Global database instance
db = JSONDatabase(os.path.join(os.path.dirname(__file__), 'database.json'))
