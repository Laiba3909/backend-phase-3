# @specs/features/ai-chatbot.md
# @specs/api/rest-endpoints.md
"""
Chat routes for AI-powered task management via natural language.
"""

from typing import Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from backend.agents.main_agent import MainAgent
from backend.auth import get_current_user_id
from backend.db import get_session
from backend.models import ChatRequest, ChatResponse, ChatSession, ChatMessage

router = APIRouter()


@router.post("/{user_id}/chat", response_model=ChatResponse)
async def chat(
    user_id: UUID,
    chat_request: ChatRequest,
    current_user_id: UUID = Depends(get_current_user_id),
    session: Session = Depends(get_session)
):
    """Handle chat messages and route to appropriate agent."""
    # Verify the user is chatting with their own endpoint
    if user_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to chat for this user"
        )
    
    # Get or create chat session
    session_id = chat_request.session_id
    if not session_id:
        session_id = str(uuid4())
    
    chat_session = session.exec(
        session.query(ChatSession).filter(
            ChatSession.user_id == user_id,
            ChatSession.session_id == session_id
        )
    ).first()
    
    if not chat_session:
        chat_session = ChatSession(
            user_id=user_id,
            session_id=session_id
        )
        session.add(chat_session)
        session.commit()
        session.refresh(chat_session)
    
    # Save user message
    user_message = ChatMessage(
        session_id=chat_session.id,
        role="user",
        content=chat_request.message
    )
    session.add(user_message)
    
    # Process message with agent
    agent = MainAgent(user_id=user_id, session=session)
    response = await agent.process_message(chat_request.message)
    
    # Save assistant response
    assistant_message = ChatMessage(
        session_id=chat_session.id,
        role="assistant",
        content=response.response,
        metadata=response.metadata
    )
    session.add(assistant_message)
    
    # Update session activity
    chat_session.last_activity_at = assistant_message.created_at
    session.add(chat_session)
    
    session.commit()
    
    return ChatResponse(
        response=response.response,
        session_id=session_id,
        metadata=response.metadata
    )


@router.get("/{user_id}/chat/sessions")
async def get_chat_sessions(
    user_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    session: Session = Depends(get_session)
):
    """Get chat sessions for a user."""
    if user_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access these sessions"
        )
    
    chat_sessions = session.exec(
        session.query(ChatSession).filter(
            ChatSession.user_id == user_id
        ).order_by(ChatSession.last_activity_at.desc())
    ).all()
    
    return [
        {
            "id": str(cs.id),
            "session_id": cs.session_id,
            "started_at": cs.started_at,
            "last_activity_at": cs.last_activity_at,
            "message_count": len(cs.messages) if hasattr(cs, 'messages') else 0
        }
        for cs in chat_sessions
    ]


@router.get("/{user_id}/chat/sessions/{session_id}/messages")
async def get_chat_messages(
    user_id: UUID,
    session_id: str,
    current_user_id: UUID = Depends(get_current_user_id),
    session: Session = Depends(get_session)
):
    """Get messages for a specific chat session."""
    if user_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access these messages"
        )
    
    chat_session = session.exec(
        session.query(ChatSession).filter(
            ChatSession.user_id == user_id,
            ChatSession.session_id == session_id
        )
    ).first()
    
    if not chat_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    messages = session.exec(
        session.query(ChatMessage).filter(
            ChatMessage.session_id == chat_session.id
        ).order_by(ChatMessage.created_at.asc())
    ).all()
    
    return [
        {
            "id": str(msg.id),
            "role": msg.role,
            "content": msg.content,
            "created_at": msg.created_at,
            "metadata": msg.metadata
        }
        for msg in messages
    ]