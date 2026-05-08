from pydantic import BaseModel, EmailStr, Field
from typing import Optional

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=100)
    name: str = Field(min_length=1, max_length=100)
    age: int = Field(ge=16, le=120)
    gender: str
    city: Optional[str] = None
    telegram_link: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: str
    name: str
    age: int
    gender: str
    city: Optional[str]
    telegram_link: Optional[str]
    answers_count: int
    likes_received: int
    current_streak: int
    longest_streak: int
    class Config:
        from_attributes = True

class UserUpdate(BaseModel):
    name: Optional[str] = None
    city: Optional[str] = None
    telegram_link: Optional[str] = None

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
