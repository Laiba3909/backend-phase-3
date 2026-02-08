# models.py
from datetime import datetime, date
from typing import Optional, List
from uuid import UUID, uuid4

from sqlmodel import Field, Relationship, SQLModel, Column
from sqlalchemy.dialects.postgresql import JSON


# ---------------------------
# User Models
# ---------------------------
class UserBase(SQLModel):
    """Base model for User with shared attributes."""
    email: str = Field(index=True, unique=True, max_length=255)
    name: Optional[str] = Field(default=None, max_length=255)
    is_active: bool = Field(default=True)


class User(UserBase, table=True):
    """User table model."""
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    password_hash: str = Field(max_length=255)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_login_at: Optional[datetime] = Field(default=None)

    # Relationships
    tasks: List["Task"] = Relationship(back_populates="user")
    chat_sessions: List["ChatSession"] = Relationship(back_populates="user")


class UserCreate(SQLModel):
    """User registration model."""
    email: str
    password: str
    name: Optional[str] = None


class UserRead(SQLModel):
    """User read model (without sensitive info)."""
    id: UUID
    email: str
    name: Optional[str]
    created_at: datetime
    is_active: bool


class UserLogin(SQLModel):
    """User login model."""
    email: str
    password: str


# ---------------------------
# Task Models
# ---------------------------
class TaskBase(SQLModel):
    """Base model for Task."""
    title: str = Field(max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    status: str = Field(default="pending")
    due_date: Optional[date] = Field(default=None)
    priority: int = Field(default=3, ge=1, le=5)
    tags: Optional[List[str]] = Field(default=None, sa_column=Column(JSON))


class Task(TaskBase, table=True):
    """Task table model."""
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="user.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = Field(default=None)

    # Relationships
    user: User = Relationship(back_populates="tasks")


class TaskCreate(TaskBase):
    """Task creation model."""
    pass


class TaskRead(TaskBase):
    """Task read model."""
    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]


class TaskUpdate(SQLModel):
    """Task update model."""
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    due_date: Optional[date] = None
    priority: Optional[int] = None
    tags: Optional[List[str]] = None


# ---------------------------
# Chat Models
# ---------------------------
class ChatSessionBase(SQLModel):
    """Base model for ChatSession."""
    session_id: str = Field(max_length=255, index=True)
    meta: Optional[dict] = Field(default={}, sa_column=Column(JSON))


class ChatSession(ChatSessionBase, table=True):
    """ChatSession table model."""
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: UUID = Field(foreign_key="user.id")
    started_at: datetime = Field(default_factory=datetime.utcnow)
    last_activity_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    user: User = Relationship(back_populates="chat_sessions")
    messages: List["ChatMessage"] = Relationship(back_populates="session")


class ChatMessageBase(SQLModel):
    """Base model for ChatMessage."""
    role: str = Field(max_length=20)  # user, assistant, system
    content: str
    meta: Optional[dict] = Field(default={}, sa_column=Column(JSON))


class ChatMessage(ChatMessageBase, table=True):
    """ChatMessage table model."""
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    session_id: UUID = Field(foreign_key="chatsession.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    session: ChatSession = Relationship(back_populates="messages")


class ChatRequest(SQLModel):
    """Chat request model."""
    message: str
    session_id: Optional[str] = None


class ChatResponse(SQLModel):
    """Chat response model."""
    response: str
    session_id: str
    meta: Optional[dict] = None


# ---------------------------
# Token Model
# ---------------------------
class Token(SQLModel):
    """JWT token response model."""
    access_token: str
    token_type: str
    user: UserRead
