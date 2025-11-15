"""
Authentication service layer
Handles user authentication, JWT tokens, and password hashing
"""
from datetime import datetime, timedelta, timezone
from typing import Optional, Annotated
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from jwt import encode, decode, ExpiredSignatureError, InvalidTokenError

from config.database import db
from config.settings import settings
from schemas.auth import UsuarioInDB, TokenData, UsuarioRegister, Usuario

# OAuth2 password bearer for token authentication
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

# Password hashing instance
pwd_context = PasswordHash.recommended()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against a hashed password"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password"""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """
    Create a JWT access token

    Args:
        data: Dictionary with data to encode in the token
        expires_delta: Optional expiration time delta

    Returns:
        Encoded JWT token string
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire})
    encoded_jwt = encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

    return encoded_jwt


async def get_user(username: str) -> Optional[UsuarioInDB]:
    """
    Get user from database by username

    Args:
        username: Username to search for

    Returns:
        UsuarioInDB object or None if not found
    """
    query = """
        SELECT id, nombre_usuario, email, password_hash, nombre_completo,
               created_at, updated_at, ultimo_acceso
        FROM usuarios
        WHERE nombre_usuario = :username
    """
    row = await db.fetch_one(query=query, values={"username": username})

    if row:
        return UsuarioInDB(**dict(row))
    return None


async def get_user_by_email(email: str) -> Optional[UsuarioInDB]:
    """Get user from database by email"""
    query = """
        SELECT id, nombre_usuario, email, password_hash, nombre_completo,
               created_at, updated_at, ultimo_acceso
        FROM usuarios
        WHERE email = :email
    """
    row = await db.fetch_one(query=query, values={"email": email})

    if row:
        return UsuarioInDB(**dict(row))
    return None


async def authenticate_user(username: str, password: str) -> UsuarioInDB | bool:
    """
    Authenticate a user with username or email and password

    Args:
        username: Username or email address
        password: Plain text password

    Returns:
        UsuarioInDB object if authentication successful, False otherwise
    """
    # Try to get user by username first
    user = await get_user(username)
    
    # If not found by username, try by email
    if not user:
        user = await get_user_by_email(username)
    
    if not user:
        return False
    if not verify_password(password, user.password_hash):
        return False

    # Update last access time
    update_query = """
        UPDATE usuarios
        SET ultimo_acceso = NOW()
        WHERE id = :user_id
    """
    await db.execute(update_query, values={"user_id": user.id})

    return user


async def register_user(user_data: UsuarioRegister) -> Usuario:
    """
    Register a new user

    Args:
        user_data: User registration data

    Returns:
        Created user object

    Raises:
        HTTPException: If username or email already exists
    """
    # Check if username exists
    existing_user = await get_user(user_data.nombre_usuario)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El nombre de usuario ya está registrado"
        )

    # Check if email exists
    existing_email = await get_user_by_email(user_data.email)
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El email ya está registrado"
        )

    # Hash password
    hashed_password = get_password_hash(user_data.password)

    # Insert user
    insert_query = """
        INSERT INTO usuarios (nombre_usuario, email, password_hash, nombre_completo)
        VALUES (:nombre_usuario, :email, :password_hash, :nombre_completo)
    """
    values = {
        "nombre_usuario": user_data.nombre_usuario,
        "email": user_data.email,
        "password_hash": hashed_password,
        "nombre_completo": user_data.nombre_completo
    }

    user_id = await db.execute(query=insert_query, values=values)

    # Get created user
    select_query = """
        SELECT id, nombre_usuario, email, nombre_completo, created_at, ultimo_acceso
        FROM usuarios
        WHERE id = :user_id
    """
    row = await db.fetch_one(select_query, values={"user_id": user_id})

    if not row:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al crear el usuario"
        )

    return Usuario(**dict(row))


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> UsuarioInDB:
    """
    Get current user from JWT token (FastAPI dependency)

    Args:
        token: JWT token from Authorization header

    Returns:
        UsuarioInDB object

    Raises:
        HTTPException: If token is invalid or expired
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudieron validar las credenciales",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        # Decode JWT token
        payload = decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str | None = payload.get("sub")

        if username is None:
            raise credentials_exception

        token_data = TokenData(username=username)

    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesión expirada, por favor vuelve a iniciar sesión",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except InvalidTokenError:
        raise credentials_exception

    # Get user from database
    user = await get_user(username=token_data.username)
    if user is None:
        raise credentials_exception

    return user


async def get_current_user_optional(token: str | None = None) -> UsuarioInDB | None:
    """
    Optional authentication - returns user if token is valid, None otherwise
    Used for endpoints that work differently for authenticated users
    """
    if not token:
        return None

    try:
        return await get_current_user(token)
    except HTTPException:
        return None
