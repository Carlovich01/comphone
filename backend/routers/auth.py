"""
Authentication router
Endpoints for user authentication: login, register, get current user
"""
from datetime import timedelta
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from schemas.auth import Token, Usuario, UsuarioRegister
from services.auth import (
    authenticate_user,
    create_access_token,
    get_current_user,
    register_user
)
from config.settings import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=Usuario, status_code=status.HTTP_201_CREATED)
async def register(user_data: UsuarioRegister):
    """
    Register a new user

    - **nombre_usuario**: Unique username (3-50 characters)
    - **email**: Valid email address
    - **password**: Password (minimum 6 characters)
    - **nombre_completo**: Optional full name
    """
    return await register_user(user_data)


@router.post("/login", response_model=Token)
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    """
    Login with username/email and password

    Returns JWT access token valid for 24 hours

    - **username**: Username or email address
    - **password**: Password
    """
    # Authenticate user
    user = await authenticate_user(form_data.username, form_data.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Create access token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.nombre_usuario},
        expires_delta=access_token_expires
    )

    return Token(access_token=access_token, token_type="bearer")


@router.get("/me", response_model=Usuario)
async def get_me(current_user: Annotated[Usuario, Depends(get_current_user)]):
    """
    Get current authenticated user information

    Requires valid JWT token in Authorization header
    """
    return Usuario(
        id=current_user.id,
        nombre_usuario=current_user.nombre_usuario,
        email=current_user.email,
        nombre_completo=current_user.nombre_completo,
        created_at=current_user.created_at,
        ultimo_acceso=current_user.ultimo_acceso
    )
