# auth.py
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Optional

from database import DatabaseManager, User

security = HTTPBearer()

class AuthManager:
    def __init__(self):
        self.db_manager = DatabaseManager()
        # In production, use environment variable
        self.secret_key = "your-secret-key-change-in-production"
        self.algorithm = "HS256"
        self.token_expire_hours = 24

    def hash_password(self, password: str) -> tuple[str, str]:
        """Hash password with salt"""
        salt = secrets.token_hex(32)
        password_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return password_hash.hex(), salt

    def verify_password(self, password: str, password_hash: str, salt: str) -> bool:
        """Verify password against hash"""
        computed_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return computed_hash.hex() == password_hash

    def create_user(self, username: str, email: str, password: str) -> User:
        """Create a new user"""
        # Check if user already exists
        existing_user = self.db_manager.get_user_by_username(username)
        if existing_user:
            raise ValueError("Username already exists")
        
        existing_email = self.db_manager.get_user_by_email(email)
        if existing_email:
            raise ValueError("Email already exists")

        # Hash password
        password_hash, salt = self.hash_password(password)
        
        # Create user
        return self.db_manager.create_user(username, email, password_hash, salt)

    def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """Authenticate user credentials"""
        user = self.db_manager.get_user_by_username(username)
        if not user:
            return None
        
        if self.verify_password(password, user.password_hash, user.salt):
            return user
        return None

    def create_token(self, user_id: int) -> str:
        """Create JWT token for user"""
        expire = datetime.now(timezone.utc) + timedelta(hours=self.token_expire_hours)
        payload = {
            "user_id": user_id,
            "exp": expire
        }
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)

    def verify_token(self, token: str) -> Optional[int]:
        """Verify JWT token and return user_id"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            user_id = payload.get("user_id")
            return user_id
        except jwt.ExpiredSignatureError:
            return None
        except jwt.JWTError:
            return None

# Dependency to get current user
def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    """Get current user from JWT token"""
    auth_manager = AuthManager()
    user_id = auth_manager.verify_token(credentials.credentials)
    
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user = auth_manager.db_manager.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user