from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional


class UserRegister(BaseModel):
    school_id: Optional[UUID] = None
    role: str  # student, teacher, admin, parent
    full_name: str
    phone_number: str
    password: str


class UserLogin(BaseModel):
    phone_number: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: UUID
    school_id: Optional[UUID] = None
    role: str
    full_name: str
    phone_number: str
    subscription_status: str
    created_at: datetime

    class Config:
        from_attributes = True