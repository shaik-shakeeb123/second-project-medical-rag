from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# ==================== Authentication ====================
class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = None
    location: Optional[str] = None


class UserLogin(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    username: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    full_name: Optional[str]
    location: Optional[str]
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ==================== Chat ====================
class ChatMessageCreate(BaseModel):
    content: str
    input_method: str = "text"  # text or voice
    session_id: Optional[int] = None


class ChatMessageResponse(BaseModel):
    id: int
    role: str
    content: str
    input_method: str
    doctor_suggestions: Optional[List[Dict]] = None
    medicine_suggestions: Optional[List[Dict]] = None
    hospital_suggestions: Optional[List[Dict]] = None
    sources: Optional[List[Dict]] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ChatSessionCreate(BaseModel):
    title: Optional[str] = "New Conversation"


class ChatSessionResponse(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: Optional[datetime]
    message_count: int = 0

    class Config:
        from_attributes = True


class ChatHistoryResponse(BaseModel):
    sessions: List[ChatSessionResponse]
    total: int


# ==================== Doctor Suggestions ====================
class DoctorSuggestion(BaseModel):
    name: str
    confidence: int
    reason: str
    description: Optional[str] = None
    common_conditions: Optional[List[str]] = None


class DoctorSuggestionsResponse(BaseModel):
    specialities: List[DoctorSuggestion]
    query: str


# ==================== Medicine Suggestions ====================
class MedicineSuggestion(BaseModel):
    name: str
    generic_name: Optional[str]
    uses: Optional[str]
    description: Optional[str]
    precautions: Optional[str]
    side_effects: Optional[List[str]] = None
    confidence: int


class MedicineSuggestionsResponse(BaseModel):
    medicines: List[MedicineSuggestion]
    query: str
    disclaimer: str = "⚠️ This is AI-generated information. Always consult a healthcare professional before taking any medication."


# ==================== Hospital Locations ====================
class HospitalLocation(BaseModel):
    name: str
    address: str
    city: str
    phone: Optional[str]
    distance: Optional[float] = None  # in km
    latitude: Optional[str]
    longitude: Optional[str]
    specializations: Optional[List[str]] = None
    rating: Optional[int]
    is_emergency: bool = True
    is_24x7: bool = False


class HospitalSearchRequest(BaseModel):
    location: Optional[str] = None  # City or coordinates
    specialization: Optional[str] = None
    radius: int = 10  # Search radius in km


class HospitalLocationsResponse(BaseModel):
    hospitals: List[HospitalLocation]
    user_location: Optional[str]
    total: int


# ==================== Voice ====================
class VoiceTranscriptionRequest(BaseModel):
    audio_data: str  # Base64 encoded audio


class VoiceTranscriptionResponse(BaseModel):
    transcribed_text: str
    language: str = "en"


# ==================== RAG Response ====================
class RAGResponse(BaseModel):
    answer: str
    context: Optional[str] = None
    doctor_suggestions: Optional[DoctorSuggestionsResponse] = None
    medicine_suggestions: Optional[MedicineSuggestionsResponse] = None
    hospital_suggestions: Optional[HospitalLocationsResponse] = None
    sources: Optional[List[Dict[str, Any]]] = None
    response_time_ms: Optional[int] = None
    llm_backend: str