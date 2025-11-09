"""
Session Management with Database Persistence
"""
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from config import settings
from database.db_session import get_db_session
from database.models import UserSession as DBUserSession


class Session:
    """Session data model (in-memory representation)"""
    def __init__(self, session_id: str, user_id: str, aws_credentials: Dict[str, str]):
        self.session_id = session_id
        self.user_id = user_id
        self.aws_credentials = aws_credentials
        self.created_at = datetime.utcnow()
        self.expires_at = self.created_at + timedelta(minutes=settings.session_timeout_minutes)
        self.user_mode: Optional[str] = None
        self.session_metadata: Dict[str, Any] = {}
    
    def is_expired(self) -> bool:
        """Check if session is expired"""
        return datetime.utcnow() > self.expires_at
    
    def extend(self):
        """Extend session expiration"""
        self.expires_at = datetime.utcnow() + timedelta(minutes=settings.session_timeout_minutes)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert session to dictionary"""
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "user_mode": self.user_mode,
            "session_metadata": self.session_metadata
        }
    
    @classmethod
    def from_db(cls, db_session: DBUserSession) -> 'Session':
        """Create Session from database model"""
        session = cls(
            session_id=db_session.id,
            user_id=db_session.user_id,
            aws_credentials=db_session.aws_credentials or {}
        )
        session.created_at = db_session.created_at
        session.expires_at = db_session.expires_at
        session.user_mode = db_session.user_mode
        session.session_metadata = db_session.session_metadata or {}
        return session
    
    def to_db(self) -> DBUserSession:
        """Convert to database model"""
        return DBUserSession(
            id=self.session_id,
            user_id=self.user_id,
            aws_credentials=self.aws_credentials,
            user_mode=self.user_mode,
            created_at=self.created_at,
            expires_at=self.expires_at,
            session_metadata=self.session_metadata
        )


class SessionManager:
    """Manages user sessions with database persistence"""
    
    def __init__(self):
        # Keep in-memory cache for performance (optional)
        self._cache: Dict[str, Session] = {}
    
    def create_session(self, user_id: str, aws_credentials: Dict[str, str]) -> Session:
        """Create a new session and save to database"""
        session_id = secrets.token_urlsafe(32)
        session = Session(session_id, user_id, aws_credentials)
        
        # Save to database
        try:
            with get_db_session() as db:
                db_session = session.to_db()
                db.add(db_session)
                # commit happens automatically in context manager
        except Exception as e:
            # If database save fails, still return session (graceful degradation)
            print(f"Warning: Failed to save session to database: {e}")
        
        # Cache in memory
        self._cache[session_id] = session
        
        return session
    
    def get_session(self, session_id: str) -> Optional[Session]:
        """Get a session by ID from database"""
        # Check cache first
        if session_id in self._cache:
            session = self._cache[session_id]
            if not session.is_expired():
                return session
            else:
                # Remove expired from cache
                del self._cache[session_id]
        
        # Load from database
        try:
            with get_db_session() as db:
                db_session = db.query(DBUserSession).filter(DBUserSession.id == session_id).first()
                
                if not db_session:
                    return None
                
                # Check if expired
                if datetime.utcnow() > db_session.expires_at:
                    # Delete expired session
                    db.delete(db_session)
                    # commit happens automatically in context manager
                    return None
                
                # Convert to Session object
                session = Session.from_db(db_session)
                
                # Update cache
                self._cache[session_id] = session
                
                return session
        except Exception as e:
            print(f"Warning: Failed to load session from database: {e}")
            return None
    
    def update_session(self, session_id: str, **kwargs):
        """Update session metadata"""
        session = self.get_session(session_id)
        if not session:
            return
        
        # Update session attributes
        for key, value in kwargs.items():
            if hasattr(session, key):
                setattr(session, key, value)
        
        # Extend expiration
        session.extend()
        
        # Update in database
        try:
            with get_db_session() as db:
                db_session = db.query(DBUserSession).filter(DBUserSession.id == session_id).first()
                if db_session:
                    for key, value in kwargs.items():
                        if hasattr(db_session, key):
                            setattr(db_session, key, value)
                    db_session.expires_at = session.expires_at
                    # commit happens automatically in context manager
        except Exception as e:
            print(f"Warning: Failed to update session in database: {e}")
        
        # Update cache
        self._cache[session_id] = session
    
    def delete_session(self, session_id: str):
        """Delete a session from database"""
        # Remove from cache
        if session_id in self._cache:
            del self._cache[session_id]
        
        # Delete from database
        try:
            with get_db_session() as db:
                db_session = db.query(DBUserSession).filter(DBUserSession.id == session_id).first()
                if db_session:
                    db.delete(db_session)
                    # commit happens automatically in context manager
        except Exception as e:
            print(f"Warning: Failed to delete session from database: {e}")
    
    def cleanup_expired_sessions(self):
        """Remove all expired sessions from database"""
        now = datetime.utcnow()
        
        try:
            with get_db_session() as db:
                expired_sessions = db.query(DBUserSession).filter(
                    DBUserSession.expires_at < now
                ).all()
                
                for db_session in expired_sessions:
                    # Remove from cache
                    if db_session.id in self._cache:
                        del self._cache[db_session.id]
                    # Delete from database
                    db.delete(db_session)
                # commit happens automatically in context manager
        except Exception as e:
            print(f"Warning: Failed to cleanup expired sessions: {e}")


# Global session manager instance
_session_manager = SessionManager()


def get_session_manager() -> SessionManager:
    """Get the global session manager"""
    return _session_manager

