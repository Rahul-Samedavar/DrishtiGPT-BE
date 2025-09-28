# models.py
from pydantic import BaseModel, EmailStr
from typing import List, Optional
from datetime import datetime
from database import ChatSession, Message, Analysis, AnalysisResult

# Auth models
class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class AuthResponse(BaseModel):
    access_token: str
    user_id: int
    username: str

# Session models
class SessionCreate(BaseModel):
    title: str

class SessionResponse(BaseModel):
    id: int
    title: str
    created_at: datetime

    @classmethod
    def from_session(cls, session: ChatSession):
        return cls(
            id=session.id,
            title=session.title,
            created_at=session.created_at
        )

# Message models
class MessageResponse(BaseModel):
    id: int
    content: str
    role: str
    file_paths: List[str]
    file_urls: List[str]  # URLs for frontend to display images
    created_at: datetime

    @classmethod
    def from_message(cls, message: Message):
        return cls(
            id=message.id,
            content=message.content,
            role=message.role,
            file_paths=message.file_paths,
            file_urls=message.file_urls,
            created_at=message.created_at
        )

class SessionDetailResponse(BaseModel):
    id: int
    title: str
    created_at: datetime
    messages: List[MessageResponse]

# Chat models
class ChatMessage(BaseModel):
    message: str
    files: Optional[List[str]] = []

class ChatResponse(BaseModel):
    message_id: int
    content: str
    role: str

# Analysis models
class AnalysisCreate(BaseModel):
    title: str
    prompt: str

class AnalysisResponse(BaseModel):
    id: int
    title: str
    prompt: str
    created_at: datetime
    results_count: int

    @classmethod
    def from_analysis(cls, analysis: Analysis, results_count: int = 0):
        return cls(
            id=analysis.id,
            title=analysis.title,
            prompt=analysis.prompt,
            created_at=analysis.created_at,
            results_count=results_count
        )

class AnalysisResultResponse(BaseModel):
    id: int
    file_url: str
    response: str
    created_at: datetime

    @classmethod
    def from_result(cls, result: AnalysisResult):
        return cls(
            id=result.id,
            file_url=result.file_url,
            response=result.response,
            created_at=result.created_at
        )

class AnalysisDetailResponse(BaseModel):
    id: int
    title: str
    prompt: str
    created_at: datetime
    results: List[AnalysisResultResponse]

class BunchAnalyzeRequest(BaseModel):
    title: str
    prompt: str