"""
Authentication Pydantic schemas
"""
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class Token(BaseModel):
    """Response model for login endpoint"""
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Token payload data"""
    username: str | None = None


class UsuarioRegister(BaseModel):
    """User registration input"""
    nombre_usuario: str = Field(..., min_length=3, max_length=50, description="Username")
    email: EmailStr = Field(..., description="Email address")
    password: str = Field(..., min_length=6, max_length=100, description="Password")
    nombre_completo: str | None = Field(None, max_length=100, description="Full name")


class UsuarioLogin(BaseModel):
    """User login input (for documentation)"""
    username: str
    password: str


class Usuario(BaseModel):
    """Public user model (response)"""
    id: int
    nombre_usuario: str
    email: str
    nombre_completo: str | None = None
    created_at: datetime
    ultimo_acceso: datetime | None = None


class UsuarioInDB(BaseModel):
    """Internal user model with hashed password"""
    id: int
    nombre_usuario: str
    email: str
    password_hash: str
    nombre_completo: str | None = None
    created_at: datetime
    updated_at: datetime
    ultimo_acceso: datetime | None = None
