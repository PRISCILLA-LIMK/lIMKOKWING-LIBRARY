from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field

# User Schemas
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6)

class UserOut(BaseModel):
    id: int
    username: str
    email: EmailStr
    role: str
    created_at: datetime

    class Config:
        from_attributes = True


# Token Schemas
class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    username: str

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None


# Author Schemas
class AuthorCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    biography: Optional[str] = None
    birth_date: Optional[str] = None


class AuthorUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    biography: Optional[str] = None
    birth_date: Optional[str] = None


class AuthorOut(BaseModel):
    id: int
    name: str
    biography: Optional[str] = None
    birth_date: Optional[str] = None

    class Config:
        from_attributes = True


# Review Schemas
class ReviewCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: str = Field(..., min_length=1)


class ReviewOut(BaseModel):
    id: int
    book_id: int
    user_id: int
    rating: int
    comment: str
    created_at: datetime
    username: Optional[str] = None  # Resolved dynamic field to show user's name

    class Config:
        from_attributes = True


# Book Schemas
class BookCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    isbn: str = Field(..., min_length=5, max_length=50)
    genre: str = Field(..., min_length=1, max_length=100)
    publication_year: int = Field(...)
    total_copies: int = Field(1, ge=1)
    author_id: int


class BookUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    isbn: Optional[str] = Field(None, min_length=5, max_length=50)
    genre: Optional[str] = Field(None, min_length=1, max_length=100)
    publication_year: Optional[int] = None
    total_copies: Optional[int] = Field(None, ge=0)
    author_id: Optional[int] = None


class BookOut(BaseModel):
    id: int
    title: str
    isbn: str
    genre: str
    publication_year: int
    total_copies: int
    available_copies: int
    author_id: int
    author: Optional[AuthorOut] = None
    reviews: List[ReviewOut] = []

    class Config:
        from_attributes = True
