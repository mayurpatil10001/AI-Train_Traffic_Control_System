from sqlalchemy.orm import Session
from sqlalchemy import Column, Integer, String, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import hashlib
import secrets
from jose import JWTError, jwt
from passlib.context import CryptContext
import logging
from ..config.settings import settings

Base = declarative_base()
logger = logging.getLogger(__name__)

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# User model
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=True)
    role = Column(String(20), default="operator")  # admin, controller, operator, viewer
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    last_login = Column(DateTime, nullable=True)
    login_attempts = Column(Integer, default=0)
    locked_until = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# Session model for tracking active sessions
class UserSession(Base):
    __tablename__ = "user_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    session_token = Column(String(255), unique=True, index=True)
    expires_at = Column(DateTime, nullable=False)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

# Pydantic models
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: Optional[EmailStr] = None
    password: str = Field(..., min_length=6, max_length=128)
    full_name: Optional[str] = Field(None, max_length=100)
    role: str = Field(default="operator")

class UserLogin(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: Optional[str]
    full_name: Optional[str]
    role: str
    is_active: bool
    is_verified: bool
    last_login: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, max_length=100)
    role: Optional[str] = None
    is_active: Optional[bool] = None

class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6, max_length=128)

class Token(BaseModel):
    access_token: str
    token_type: str
    expires_in: int
    user: UserResponse

class AuthService:
    def __init__(self, db_session: Session):
        self.db = db_session
        self.max_login_attempts = 5
        self.lockout_duration = timedelta(minutes=15)
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash"""
        return pwd_context.verify(plain_password, hashed_password)
    
    def get_password_hash(self, password: str) -> str:
        """Hash password"""
        return pwd_context.hash(password)
    
    def create_access_token(self, data: dict) -> str:
        """Create JWT access token"""
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
        to_encode.update({"exp": expire})
        
        encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
        return encoded_jwt
    
    def verify_token(self, token: str) -> Optional[dict]:
        """Verify JWT token"""
        try:
            payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
            username: str = payload.get("sub")
            if username is None:
                return None
            return payload
        except JWTError:
            return None
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username"""
        return self.db.query(User).filter(User.username == username).first()
    
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        return self.db.query(User).filter(User.email == email).first()
    
    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        return self.db.query(User).filter(User.id == user_id).first()
    
    def create_user(self, user_data: UserCreate) -> User:
        """Create new user"""
        # Check if username already exists
        if self.get_user_by_username(user_data.username):
            raise ValueError("Username already exists")
        
        # Check if email already exists
        if user_data.email and self.get_user_by_email(user_data.email):
            raise ValueError("Email already exists")
        
        # Validate role
        valid_roles = ["admin", "controller", "operator", "viewer"]
        if user_data.role not in valid_roles:
            raise ValueError(f"Invalid role. Must be one of: {valid_roles}")
        
        # Hash password
        hashed_password = self.get_password_hash(user_data.password)
        
        # Create user
        user = User(
            username=user_data.username,
            email=user_data.email,
            password_hash=hashed_password,
            full_name=user_data.full_name,
            role=user_data.role
        )
        
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        
        logger.info(f"Created user {user.username} with role {user.role}")
        return user
    
    def authenticate_user(self, username: str, password: str, ip_address: str = None) -> Optional[User]:
        """Authenticate user with username and password"""
        user = self.get_user_by_username(username)
        if not user:
            return None
        
        # Check if account is locked
        if user.locked_until and user.locked_until > datetime.utcnow():
            logger.warning(f"Login attempt for locked account: {username}")
            return None
        
        # Check if account is active
        if not user.is_active:
            logger.warning(f"Login attempt for inactive account: {username}")
            return None
        
        # Verify password
        if not self.verify_password(password, user.password_hash):
            # Increment login attempts
            user.login_attempts += 1
            
            # Lock account if too many failed attempts
            if user.login_attempts >= self.max_login_attempts:
                user.locked_until = datetime.utcnow() + self.lockout_duration
                logger.warning(f"Account locked due to failed login attempts: {username}")
            
            self.db.commit()
            return None
        
        # Reset login attempts on successful login
        user.login_attempts = 0
        user.locked_until = None
        user.last_login = datetime.utcnow()
        self.db.commit()
        
        logger.info(f"User {username} authenticated successfully from {ip_address}")
        return user
    
    def login(self, login_data: UserLogin, ip_address: str = None, user_agent: str = None) -> Optional[Token]:
        """Login user and create session"""
        user = self.authenticate_user(login_data.username, login_data.password, ip_address)
        if not user:
            return None
        
        # Create access token
        token_data = {"sub": user.username, "user_id": user.id, "role": user.role}
        access_token = self.create_access_token(token_data)
        
        # Create session record
        session_token = secrets.token_urlsafe(32)
        session = UserSession(
            user_id=user.id,
            session_token=session_token,
            expires_at=datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes),
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        self.db.add(session)
        self.db.commit()
        
        return Token(
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.access_token_expire_minutes * 60,
            user=UserResponse.from_orm(user)
        )
    
    def logout(self, token: str) -> bool:
        """Logout user and invalidate session"""
        payload = self.verify_token(token)
        if not payload:
            return False
        
        user_id = payload.get("user_id")
        if not user_id:
            return False
        
        # Deactivate all sessions for user
        sessions = self.db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.is_active == True
        ).all()
        
        for session in sessions:
            session.is_active = False
        
        self.db.commit()
        
        logger.info(f"User {user_id} logged out")
        return True
    
    def get_current_user(self, token: str) -> Optional[User]:
        """Get current user from token"""
        payload = self.verify_token(token)
        if not payload:
            return None
        
        username = payload.get("sub")
        if not username:
            return None
        
        user = self.get_user_by_username(username)
        return user
    
    def update_user(self, user_id: int, update_data: UserUpdate, current_user: User) -> Optional[User]:
        """Update user information"""
        user = self.get_user_by_id(user_id)
        if not user:
            return None
        
        # Check permissions
        if not self.can_modify_user(current_user, user):
            raise ValueError("Insufficient permissions to modify user")
        
        # Update fields
        update_dict = update_data.dict(exclude_unset=True)
        for field, value in update_dict.items():
            if field == "role" and not self.can_change_role(current_user):
                continue
            setattr(user, field, value)
        
        user.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(user)
        
        logger.info(f"User {user.username} updated by {current_user.username}")
        return user
    
    def change_password(self, user_id: int, password_data: PasswordChange) -> bool:
        """Change user password"""
        user = self.get_user_by_id(user_id)
        if not user:
            return False
        
        # Verify current password
        if not self.verify_password(password_data.current_password, user.password_hash):
            return False
        
        # Update password
        user.password_hash = self.get_password_hash(password_data.new_password)
        user.updated_at = datetime.utcnow()
        self.db.commit()
        
        logger.info(f"Password changed for user {user.username}")
        return True
    
    def delete_user(self, user_id: int, current_user: User) -> bool:
        """Delete user"""
        user = self.get_user_by_id(user_id)
        if not user:
            return False
        
        # Check permissions
        if not self.can_modify_user(current_user, user) or current_user.role != "admin":
            raise ValueError("Insufficient permissions to delete user")
        
        # Don't allow deleting yourself
        if user.id == current_user.id:
            raise ValueError("Cannot delete your own account")
        
        self.db.delete(user)
        self.db.commit()
        
        logger.info(f"User {user.username} deleted by {current_user.username}")
        return True
    
    def can_modify_user(self, current_user: User, target_user: User) -> bool:
        """Check if current user can modify target user"""
        # Admin can modify anyone except other admins (unless they are the same user)
        if current_user.role == "admin":
            return target_user.role != "admin" or current_user.id == target_user.id
        
        # Users can only modify themselves
        return current_user.id == target_user.id
    
    def can_change_role(self, current_user: User) -> bool:
        """Check if current user can change roles"""
        return current_user.role == "admin"
    
    def get_all_users(self, current_user: User) -> List[User]:
        """Get all users (admin only)"""
        if current_user.role != "admin":
            raise ValueError("Insufficient permissions")
        
        return self.db.query(User).all()
    
    def get_active_sessions(self, user_id: int) -> List[UserSession]:
        """Get active sessions for user"""
        return self.db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.is_active == True,
            UserSession.expires_at > datetime.utcnow()
        ).all()
    
    def revoke_session(self, session_id: int, current_user: User) -> bool:
        """Revoke specific session"""
        session = self.db.query(UserSession).filter(UserSession.id == session_id).first()
        if not session:
            return False
        
        # Users can only revoke their own sessions, admins can revoke any
        if session.user_id != current_user.id and current_user.role != "admin":
            raise ValueError("Cannot revoke other user's session")
        
        session.is_active = False
        self.db.commit()
        
        return True
    
    def cleanup_expired_sessions(self) -> int:
        """Clean up expired sessions"""
        expired_sessions = self.db.query(UserSession).filter(
            UserSession.expires_at < datetime.utcnow()
        ).all()
        
        count = len(expired_sessions)
        for session in expired_sessions:
            self.db.delete(session)
        
        self.db.commit()
        
        logger.info(f"Cleaned up {count} expired sessions")
        return count
    
    def get_user_activity(self, user_id: int, days: int = 7) -> Dict:
        """Get user activity statistics"""
        user = self.get_user_by_id(user_id)
        if not user:
            return {}
        
        # Get session history
        since = datetime.utcnow() - timedelta(days=days)
        sessions = self.db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.created_at >= since
        ).all()
        
        # Calculate statistics
        total_sessions = len(sessions)
        active_sessions = len([s for s in sessions if s.is_active])
        unique_ips = len(set(s.ip_address for s in sessions if s.ip_address))
        
        # Get login times
        login_times = [s.created_at.hour for s in sessions]
        most_active_hour = max(set(login_times), key=login_times.count) if login_times else None
        
        return {
            'user_id': user_id,
            'username': user.username,
            'period_days': days,
            'total_sessions': total_sessions,
            'active_sessions': active_sessions,
            'unique_ip_addresses': unique_ips,
            'most_active_hour': most_active_hour,
            'last_login': user.last_login.isoformat() if user.last_login else None,
            'account_age_days': (datetime.utcnow() - user.created_at).days
        }
    
    def reset_password(self, username: str, new_password: str, current_user: User) -> bool:
        """Reset user password (admin only)"""
        if current_user.role != "admin":
            raise ValueError("Insufficient permissions")
        
        user = self.get_user_by_username(username)
        if not user:
            return False
        
        user.password_hash = self.get_password_hash(new_password)
        user.login_attempts = 0
        user.locked_until = None
        user.updated_at = datetime.utcnow()
        
        # Invalidate all sessions
        sessions = self.db.query(UserSession).filter(UserSession.user_id == user.id).all()
        for session in sessions:
            session.is_active = False
        
        self.db.commit()
        
        logger.info(f"Password reset for user {username} by admin {current_user.username}")
        return True
    
    def unlock_account(self, username: str, current_user: User) -> bool:
        """Unlock locked account (admin only)"""
        if current_user.role != "admin":
            raise ValueError("Insufficient permissions")
        
        user = self.get_user_by_username(username)
        if not user:
            return False
        
        user.login_attempts = 0
        user.locked_until = None
        user.updated_at = datetime.utcnow()
        self.db.commit()
        
        logger.info(f"Account {username} unlocked by admin {current_user.username}")
        return True