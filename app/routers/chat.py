import time
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database import get_db
from app.models import User, ChatSession, ChatMessage
from app.schemas import (
    ChatMessageCreate,
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionResponse,
    ChatHistoryResponse,
    RAGResponse,
    VoiceTranscriptionResponse,
)
from app.auth import get_current_active_user
from services.rag_service import rag_service
from services.doctor_service import doctor_service
from services.medicine_service import medicine_service
from services.hospital_service import hospital_service
from services.voice_service import voice_service

router = APIRouter()


@router.post("/sessions", response_model=ChatSessionResponse)
async def create_chat_session(
    session_data: ChatSessionCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create a new chat session"""
    
    new_session = ChatSession(
        user_id=current_user.id,
        title=session_data.title
    )
    
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    
    return ChatSessionResponse(
        id=new_session.id,
        title=new_session.title,
        created_at=new_session.created_at,
        updated_at=new_session.updated_at,
        message_count=0
    )


@router.get("/sessions", response_model=ChatHistoryResponse)
async def get_chat_sessions(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user's chat history (sessions)"""
    
    sessions = (
        db.query(ChatSession)
        .filter(ChatSession.user_id == current_user.id)
        .filter(ChatSession.is_archived == False)
        .order_by(desc(ChatSession.updated_at))
        .offset(skip)
        .limit(limit)
        .all()
    )
    
    total = (
        db.query(ChatSession)
        .filter(ChatSession.user_id == current_user.id)
        .filter(ChatSession.is_archived == False)
        .count()
    )
    
    sessions_response = []
    for session in sessions:
        message_count = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session.id)
            .count()
        )
        
        sessions_response.append(
            ChatSessionResponse(
                id=session.id,
                title=session.title,
                created_at=session.created_at,
                updated_at=session.updated_at,
                message_count=message_count
            )
        )
    
    return ChatHistoryResponse(sessions=sessions_response, total=total)


@router.get("/sessions/{session_id}/messages", response_model=List[ChatMessageResponse])
async def get_session_messages(
    session_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get all messages in a chat session"""
    
    # Verify session belongs to user
    session = (
        db.query(ChatSession)
        .filter(ChatSession.id == session_id)
        .filter(ChatSession.user_id == current_user.id)
        .first()
    )
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at)
        .all()
    )
    
    return messages


@router.post("/message", response_model=RAGResponse)
async def send_message(
    message_data: ChatMessageCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Send a message and get AI response with all features"""
    
    start_time = time.time()
    
    # Create or get session
    if message_data.session_id:
        session = (
            db.query(ChatSession)
            .filter(ChatSession.id == message_data.session_id)
            .filter(ChatSession.user_id == current_user.id)
            .first()
        )
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found"
            )
    else:
        # Create new session
        session = ChatSession(
            user_id=current_user.id,
            title=message_data.content[:50] + "..." if len(message_data.content) > 50 else message_data.content
        )
        db.add(session)
        db.commit()
        db.refresh(session)
    
    # Save user message
    user_message = ChatMessage(
        session_id=session.id,
        user_id=current_user.id,
        role="user",
        content=message_data.content,
        input_method=message_data.input_method
    )
    db.add(user_message)
    db.commit()
    
    # Get RAG response
    rag_result = rag_service.query(message_data.content)
    
    # Get doctor suggestions
    doctor_suggestions = doctor_service.suggest_specialists(
        message_data.content,
        rag_result["context"],
        method="hybrid"
    )
    
    # Get medicine suggestions
    medicine_suggestions = medicine_service.suggest_medicines(
        message_data.content,
        rag_result["context"],
        method="llm"
    )
    
    # Get hospital locations if user has location
    hospital_suggestions = None
    if current_user.location:
        hospital_suggestions = hospital_service.find_nearby_hospitals(
            location=current_user.location,
            specialization=doctor_suggestions["specialities"][0]["name"] if doctor_suggestions["specialities"] else None,
            db=db
        )
    
    # Save assistant message
    assistant_message = ChatMessage(
        session_id=session.id,
        user_id=current_user.id,
        role="assistant",
        content=rag_result["answer"],
        input_method="text",
        context_used=rag_result["context"],
        sources=rag_result["sources"],
        doctor_suggestions=doctor_suggestions,
        medicine_suggestions=medicine_suggestions,
        hospital_suggestions=hospital_suggestions,
        llm_backend=rag_result["llm_backend"],
        response_time=rag_result["response_time_ms"]
    )
    db.add(assistant_message)
    db.commit()
    
    total_time_ms = int((time.time() - start_time) * 1000)
    
    return RAGResponse(
        answer=rag_result["answer"],
        context=rag_result["context"][:500],  # Truncate for response
        doctor_suggestions=doctor_suggestions,
        medicine_suggestions=medicine_suggestions,
        hospital_suggestions=hospital_suggestions,
        sources=rag_result["sources"],
        response_time_ms=total_time_ms,
        llm_backend=rag_result["llm_backend"]
    )


@router.post("/transcribe", response_model=VoiceTranscriptionResponse)
async def transcribe_voice(
    audio_file: UploadFile = File(...),
    language: str = "en-US",
    current_user: User = Depends(get_current_active_user)
):
    """Transcribe voice input to text"""
    
    # Read audio file
    audio_bytes = await audio_file.read()
    
    # Save temporarily and transcribe
    import tempfile
    import os
    
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name
    
    try:
        transcribed_text = voice_service.transcribe_from_file(tmp_path, language)
        
        if not transcribed_text:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not transcribe audio"
            )
        
        return VoiceTranscriptionResponse(
            transcribed_text=transcribed_text,
            language=language
        )
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete a chat session"""
    
    session = (
        db.query(ChatSession)
        .filter(ChatSession.id == session_id)
        .filter(ChatSession.user_id == current_user.id)
        .first()
    )
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    db.delete(session)
    db.commit()
    
    return {"message": "Session deleted successfully"}