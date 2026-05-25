from enum import Enum
from typing import Optional
from pydantic import BaseModel
from pydantic import EmailStr

class UserRole(str, Enum):
    ADMIN = "admin"
    Manager = "manager"
    GUEST = "guest"

class CreateUserRequest(BaseModel):
    username: str
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    role: str

    total_todos: int
    total_categories: int

    class Config:
        from_attributes = True

class UserUpdate(BaseModel):
    username:Optional[str] = None
    email:Optional[EmailStr] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    role: Optional[UserRole] = None

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class Token(BaseModel):
    access_token:str
    token_type:str

class TokenLoginResponse(Token):
    refresh_token: str

class TokenRefreshResponse(Token):
    pass

class ChangeUserPassword(BaseModel):
    curr_password:str
    new_password:str