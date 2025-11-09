"""
Authentication API endpoints
"""
from fastapi import APIRouter, HTTPException, Depends, Cookie, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
from pydantic import BaseModel
from auth.aws_sso import AWSSSOAuth
from auth.session_manager import get_session_manager, Session
from services.aws_service import AWSService

router = APIRouter(prefix="/api/auth", tags=["authentication"])
security = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    """Login request model"""
    access_key_id: str
    secret_access_key: str
    session_token: Optional[str] = None
    user_mode: Optional[str] = "beginner"


class LoginResponse(BaseModel):
    """Login response model"""
    session_id: str
    user_id: str
    expires_at: str
    aws_account_id: Optional[str] = None


class SessionResponse(BaseModel):
    """Session information response"""
    session_id: str
    user_id: str
    user_mode: Optional[str]
    expires_at: str
    aws_account_id: Optional[str] = None


async def get_current_session(
    session_id: Optional[str] = Cookie(None),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[Session]:
    """Get current session from cookie or bearer token"""
    session_manager = get_session_manager()
    
    # Try cookie first
    if session_id:
        session = session_manager.get_session(session_id)
        if session:
            return session
    
    # Try bearer token
    if credentials:
        session = session_manager.get_session(credentials.credentials)
        if session:
            return session
    
    return None


@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest, response: Response):
    """Authenticate with AWS credentials"""
    from datetime import datetime, timedelta
    from config import settings
    
    aws_auth = AWSSSOAuth()
    
    # Validate credentials
    credentials = {
        "access_key_id": request.access_key_id,
        "secret_access_key": request.secret_access_key,
        "session_token": request.session_token
    }
    
    validation = aws_auth.validate_credentials(credentials)
    if not validation.get("valid"):
        raise HTTPException(
            status_code=401,
            detail=f"Invalid AWS credentials: {validation.get('error', 'Unknown error')}"
        )
    
    # Create session
    session_manager = get_session_manager()
    user_id = validation.get("user_id", "unknown")
    session = session_manager.create_session(user_id, credentials)
    session.user_mode = request.user_mode
    
    # Update session in database with user_mode
    session_manager.update_session(session.session_id, user_mode=request.user_mode)
    
    # Set cookie with session ID
    expires_seconds = settings.session_timeout_minutes * 60
    response.set_cookie(
        key="session_id",
        value=session.session_id,
        max_age=expires_seconds,
        httponly=True,
        samesite="lax",
        secure=False  # Set to True in production with HTTPS
    )
    
    return LoginResponse(
        session_id=session.session_id,
        user_id=session.user_id,
        expires_at=session.expires_at.isoformat(),
        aws_account_id=validation.get("account_id")
    )


@router.post("/logout")
async def logout(response: Response, session: Session = Depends(get_current_session)):
    """Logout and invalidate session"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    session_manager = get_session_manager()
    session_manager.delete_session(session.session_id)
    
    # Clear cookie
    response.delete_cookie(key="session_id")
    
    return {"message": "Logged out successfully"}


@router.get("/session", response_model=SessionResponse)
async def get_session(session: Session = Depends(get_current_session)):
    """Get current session information and extend session"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Extend session expiration on each request (keep session alive)
    session_manager = get_session_manager()
    session_manager.update_session(session.session_id)
    
    # Get AWS account info
    aws_service = AWSService(credentials=session.aws_credentials)
    validation = aws_service.validate_credentials()
    aws_account_id = validation.get("account_id") if validation.get("valid") else None
    
    # Get updated session after extension
    updated_session = session_manager.get_session(session.session_id)
    if updated_session:
        session = updated_session
    
    return SessionResponse(
        session_id=session.session_id,
        user_id=session.user_id,
        user_mode=session.user_mode,
        expires_at=session.expires_at.isoformat(),
        aws_account_id=aws_account_id
    )


@router.get("/validate")
async def validate_credentials(session: Session = Depends(get_current_session)):
    """Validate current session credentials"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    aws_service = AWSService(credentials=session.aws_credentials)
    validation = aws_service.validate_credentials()
    
    return validation

