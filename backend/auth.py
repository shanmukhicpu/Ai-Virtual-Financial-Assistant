import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
import hashlib
from pydantic import BaseModel

# Secret key for JWT signing (use environment variable or default)
SECRET_KEY = os.getenv("JWT_SECRET", "super-secret-finance-assistant-key-2026")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# Hashing utility using hashlib (SHA-256 with static salt for local demo stability)
SALT = "finance_assistant_salt_2026_"

def get_password_hash(password: str) -> str:
    return hashlib.sha256((SALT + password).encode('utf-8')).hexdigest()

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return get_password_hash(plain_password) == hashed_password

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None

# Mock database for user accounts
# Password hash for "password123" is:
# $2b$12$EixZaYVK1fsAH1rf4i3HYO.JpI99d7UinIuXGZynqC21eE8k8yM8i (or generated programmatically)
USERS_DB: Dict[str, Dict[str, Any]] = {
    "user@finance.ai": {
        "id": "e8a49c67-6a1a-4d43-85f2-9ad282531aa1",
        "email": "user@finance.ai",
        "full_name": "Alex Carter",
        "hashed_password": get_password_hash("password123"),
        "role": "user",
        "is_mfa_enabled": True,
        "mfa_secret": "JBSWY3DPEHPK3PXP" # Base32 secret
    },
    "admin@finance.ai": {
        "id": "a9019b7d-304b-4b2a-8bf8-192a95cbb201",
        "email": "admin@finance.ai",
        "full_name": "Chief Security Officer",
        "hashed_password": get_password_hash("admin123"),
        "role": "admin",
        "is_mfa_enabled": False,
        "mfa_secret": None
    }
}

# Passlib verify/hash definitions removed - now defined above using hashlib

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme)) -> Dict[str, Any]:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
        token_data = TokenData(email=email, role=payload.get("role"))
    except JWTError:
        raise credentials_exception
        
    user = USERS_DB.get(token_data.email)
    if user is None:
        raise credentials_exception
    return user

async def get_admin_user(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operation restricted to Administrators only"
        )
    return current_user
