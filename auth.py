# auth.py
import os
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext
from dotenv import load_dotenv

from database import DatabaseManager, User

# Load environment variables
load_dotenv()

# Security configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-this-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30 * 24 * 60  # 30 days

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

class AuthManager:
    def __init__(self):
        self.db_manager = DatabaseManager()

    def _hash_password(self, password: str, salt: str) -> str:
        """Hash password with salt"""
        return hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000).hex()

    def _generate_salt(self) -> str:
        """Generate a random salt"""
        return secrets.token_hex(16)

    def create_user(self, username: str, email: str, password: str) -> User:
        """Create a new user with hashed password"""
        # Check if user already exists
        existing_user = self.db_manager.get_user_by_username(username)
        if existing_user:
            raise ValueError("Username already exists")
        
        existing_email = self.db_manager.get_user_by_email(email)
        if existing_email:
            raise ValueError("Email already registered")
        
        # Generate salt and hash password
        salt = self._generate_salt()
        password_hash = self._hash_password(password, salt)
        
        # Create user in database
        return self.db_manager.create_user(username, email, password_hash, salt)

    def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """Authenticate user with username and password"""
        user = self.db_manager.get_user_by_username(username)
        if not user:
            return None
        
        # Verify password
        password_hash = self._hash_password(password, user.salt)
        if password_hash != user.password_hash:
            return None
        
        return user

    def create_token(self, user_id: int) -> str:
        """Create JWT token for user"""
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        to_encode = {"sub": str(user_id), "exp": expire}
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt

    def verify_token(self, token: str) -> Optional[int]:
        """Verify JWT token and return user ID"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            user_id: str = payload.get("sub")
            if user_id is None:
                return None
            return int(user_id)
        except JWTError:
            return None

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    """Get current authenticated user"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        token = credentials.credentials
        auth_manager = AuthManager()
        user_id = auth_manager.verify_token(token)
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    user = auth_manager.db_manager.get_user_by_id(user_id)
    if user is None:
        raise credentials_exception
    
    return user