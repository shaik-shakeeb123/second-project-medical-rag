from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class User(Base):
    """User account model"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # User preferences
    preferred_language = Column(String, default="en")
    location = Column(String, nullable=True)  # City for hospital recommendations
    
    # Relationships
    chat_sessions = relationship("ChatSession", back_populates="user", cascade="all, delete-orphan")
    chat_messages = relationship("ChatMessage", back_populates="user", cascade="all, delete-orphan")


class ChatSession(Base):
    """Chat conversation sessions"""
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String, default="New Conversation")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    is_archived = Column(Boolean, default=False)
    
    # Relationships
    user = relationship("User", back_populates="chat_sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")


class ChatMessage(Base):
    """Individual chat messages"""
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Message content
    role = Column(String, nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    
    # Input method
    input_method = Column(String, default="text")  # 'text' or 'voice'
    
    # RAG metadata
    context_used = Column(Text, nullable=True)  # Retrieved context
    sources = Column(JSON, nullable=True)  # List of sources
    
    # Feature outputs
    doctor_suggestions = Column(JSON, nullable=True)
    medicine_suggestions = Column(JSON, nullable=True)
    hospital_suggestions = Column(JSON, nullable=True)
    
    # Metadata
    llm_backend = Column(String, nullable=True)  # Which LLM was used
    response_time = Column(Integer, nullable=True)  # Response time in ms
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    session = relationship("ChatSession", back_populates="messages")
    user = relationship("User", back_populates="chat_messages")


class DoctorSpecialization(Base):
    """Pre-defined doctor specializations"""
    __tablename__ = "doctor_specializations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    description = Column(Text, nullable=True)
    keywords = Column(JSON, nullable=True)  # Keywords for matching
    common_conditions = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class MedicineInfo(Base):
    """Medicine information cache"""
    __tablename__ = "medicine_info"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    generic_name = Column(String, nullable=True)
    brand_names = Column(JSON, nullable=True)
    description = Column(Text, nullable=True)
    uses = Column(Text, nullable=True)
    side_effects = Column(JSON, nullable=True)
    precautions = Column(Text, nullable=True)
    dosage_info = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Hospital(Base):
    """Hospital information"""
    __tablename__ = "hospitals"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    address = Column(Text, nullable=False)
    city = Column(String, nullable=False)
    state = Column(String, nullable=True)
    country = Column(String, default="India")
    phone = Column(String, nullable=True)
    email = Column(String, nullable=True)
    website = Column(String, nullable=True)
    
    # Location
    latitude = Column(String, nullable=True)
    longitude = Column(String, nullable=True)
    
    # Specializations available
    specializations = Column(JSON, nullable=True)
    
    # Ratings and reviews
    rating = Column(Integer, nullable=True)
    total_reviews = Column(Integer, default=0)
    
    # Metadata
    is_emergency = Column(Boolean, default=True)
    is_24x7 = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())