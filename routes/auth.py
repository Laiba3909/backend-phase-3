# @specs/features/authentication.md
# @specs/api/rest-endpoints.md
"""
Authentication routes for user registration, login, and profile management.
"""

from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer
from sqlmodel import Session

from backend.auth import (
    authenticate_user,
    create_access_token,
    get_current_user,
    register_user,
)
from backend.config import settings
from backend.db import get_session
from backend.models import User, UserCreate, UserLogin, Token, UserRead

router = APIRouter()
security = HTTPBearer()


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(
    user_create: UserCreate,
    session: Session = Depends(get_session)
):
    """Register a new user."""
    try:
        user = register_user(user_create, session)
        
        # Create access token
        access_token = create_access_token(
            data={"sub": str(user.id)},
            expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        
        return Token(
            access_token=access_token,
            token_type="bearer",
            user=UserRead.from_orm(user)
        )
    except HTTPException as e:
        raise e
    except Exception as e:
        print(f"Registration error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )


@router.post("/login", response_model=Token)
async def login(
    user_login: UserLogin,
    session: Session = Depends(get_session)
):
    """Login existing user."""
    user = await authenticate_user(
        user_login.email, 
        user_login.password, 
        session
    )
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    
    # Create access token
    access_token = create_access_token(
        data={"sub": str(user.id)},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserRead.from_orm(user)
    )


@router.get("/me", response_model=UserRead)
async def read_current_user(
    current_user: User = Depends(get_current_user)
):
    """Get current user information."""
    return UserRead.from_orm(current_user)


@router.post("/logout")
async def logout():
    """Logout user (invalidate token on client side)."""
    return {"message": "Successfully logged out"}