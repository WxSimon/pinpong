"""
Core data models.
"""

from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel


@dataclass
class User:
    id: int
    email: str
    hashed_password: str
    nickname: Optional[str] = None
    avatar: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Video:
    id: int
    user_id: int
    filename: str
    original_name: str
    mime_type: str
    size: int
    duration: Optional[float] = None
    width: Optional[int] = None
    height: Optional[int] = None
    file_path: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Clip:
    id: int
    user_id: int
    video_id: int
    filename: Optional[str] = None
    segments: List[dict] = field(default_factory=list)
    status: str = "pending"
    error_message: Optional[str] = None
    output_path: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)


# Pydantic schemas for API request/response
class UserCreate(BaseModel):
    email: str
    password: str
    nickname: Optional[str] = None


class UserLogin(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    nickname: Optional[str]
    avatar: Optional[str]


class Segment(BaseModel):
    start: float
    end: float


class AnalyzeResponse(BaseModel):
    segments: List[dict]
    duration: float
    total_rallies: int
    message: str
