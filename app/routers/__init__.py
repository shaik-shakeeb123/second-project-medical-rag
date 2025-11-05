# backend/app/routers/__init__.py
"""API Routers"""

# backend/app/routers/doctors.py
from fastapi import APIRouter, Depends
from app.auth import get_current_active_user
from app.models import User
from app.schemas import DoctorSuggestionsResponse
from services.doctor_service import doctor_service

router = APIRouter()

@router.post("/suggest", response_model=DoctorSuggestionsResponse)
async def suggest_doctors(
    query: str,
    context: str = "",
    method: str = "hybrid",
    current_user: User = Depends(get_current_active_user)
):
    """Get doctor specialization suggestions"""
    return doctor_service.suggest_specialists(query, context, method)


# backend/app/routers/medicines.py
from fastapi import APIRouter, Depends
from app.auth import get_current_active_user
from app.models import User
from app.schemas import MedicineSuggestionsResponse
from services.medicine_service import medicine_service

router = APIRouter()

@router.post("/suggest", response_model=MedicineSuggestionsResponse)
async def suggest_medicines(
    query: str,
    context: str = "",
    current_user: User = Depends(get_current_active_user)
):
    """Get medicine suggestions"""
    return medicine_service.suggest_medicines(query, context, method="llm")

@router.get("/details/{medicine_name}")
async def get_medicine_details(
    medicine_name: str,
    current_user: User = Depends(get_current_active_user)
):
    """Get detailed medicine information"""
    details = medicine_service.get_medicine_details(medicine_name)
    if not details:
        return {"error": "Medicine not found"}
    return details


# backend/app/routers/hospitals.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.auth import get_current_active_user
from app.models import User
from app.database import get_db
from app.schemas import HospitalSearchRequest, HospitalLocationsResponse
from services.hospital_service import hospital_service

router = APIRouter()

@router.post("/search", response_model=HospitalLocationsResponse)
async def search_hospitals(
    search_data: HospitalSearchRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Search for nearby hospitals"""
    location = search_data.location or current_user.location
    
    if not location:
        return {
            "hospitals": [],
            "user_location": None,
            "total": 0,
            "error": "Location not provided"
        }
    
    return hospital_service.find_nearby_hospitals(
        location=location,
        specialization=search_data.specialization,
        radius=search_data.radius,
        use_google=True,
        db=db
    )