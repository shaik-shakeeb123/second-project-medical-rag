import requests
from typing import List, Dict, Optional, Tuple
from geopy.distance import geodesic
from sqlalchemy.orm import Session
from app.models import Hospital
from app.config import settings


class HospitalService:
    """Service for finding nearby hospitals"""
    
    def __init__(self):
        self.google_maps_api_key = settings.GOOGLE_MAPS_API_KEY
    
    def get_coordinates_from_location(self, location: str) -> Optional[Tuple[float, float]]:
        """Convert location string to coordinates using geocoding"""
        if not self.google_maps_api_key:
            print("⚠️ Google Maps API key not configured")
            return None
        
        try:
            url = "https://maps.googleapis.com/maps/api/geocode/json"
            params = {
                "address": location,
                "key": self.google_maps_api_key
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            if data["status"] == "OK" and data.get("results"):
                location_data = data["results"][0]["geometry"]["location"]
                return (location_data["lat"], location_data["lng"])
        except Exception as e:
            print(f"⚠️ Geocoding failed: {e}")
        
        return None
    
    def search_google_places(
        self,
        latitude: float,
        longitude: float,
        radius: int = 10000,
        specialization: Optional[str] = None
    ) -> List[Dict]:
        """Search hospitals using Google Places API"""
        if not self.google_maps_api_key:
            return []
        
        try:
            url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
            
            # Build query
            keyword = "hospital"
            if specialization:
                keyword = f"{specialization} hospital"
            
            params = {
                "location": f"{latitude},{longitude}",
                "radius": radius,
                "type": "hospital",
                "keyword": keyword,
                "key": self.google_maps_api_key
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            if data["status"] == "OK":
                hospitals = []
                
                for place in data.get("results", []):
                    hospital_lat = place["geometry"]["location"]["lat"]
                    hospital_lng = place["geometry"]["location"]["lng"]
                    
                    # Calculate distance
                    distance = geodesic(
                        (latitude, longitude),
                        (hospital_lat, hospital_lng)
                    ).kilometers
                    
                    hospitals.append({
                        "name": place.get("name"),
                        "address": place.get("vicinity"),
                        "latitude": str(hospital_lat),
                        "longitude": str(hospital_lng),
                        "distance": round(distance, 2),
                        "rating": place.get("rating"),
                        "is_open_now": place.get("opening_hours", {}).get("open_now"),
                        "total_reviews": place.get("user_ratings_total", 0),
                        "place_id": place.get("place_id"),
                    })
                
                # Sort by distance
                hospitals.sort(key=lambda x: x["distance"])
                return hospitals
        except Exception as e:
            print(f"⚠️ Google Places search failed: {e}")
        
        return []
    
    def get_hospital_details(self, place_id: str) -> Optional[Dict]:
        """Get detailed information about a hospital"""
        if not self.google_maps_api_key:
            return None
        
        try:
            url = "https://maps.googleapis.com/maps/api/place/details/json"
            params = {
                "place_id": place_id,
                "fields": "name,formatted_address,formatted_phone_number,website,opening_hours,rating,reviews",
                "key": self.google_maps_api_key
            }
            
            response = requests.get(url, params=params, timeout=10)
            data = response.json()
            
            if data["status"] == "OK":
                return data.get("result")
        except Exception as e:
            print(f"⚠️ Hospital details lookup failed: {e}")
        
        return None
    
    def find_hospitals_from_db(
        self,
        db: Session,
        city: str,
        specialization: Optional[str] = None,
        limit: int = 10
    ) -> List[Hospital]:
        """Find hospitals from local database"""
        query = db.query(Hospital).filter(Hospital.city.ilike(f"%{city}%"))
        
        if specialization:
            # Filter by specialization (stored as JSON array)
            query = query.filter(
                Hospital.specializations.contains([specialization])
            )
        
        return query.limit(limit).all()
    
    def find_nearby_hospitals(
        self,
        location: str,
        specialization: Optional[str] = None,
        radius: int = 10,
        use_google: bool = True,
        db: Optional[Session] = None
    ) -> Dict:
        """
        Main method to find nearby hospitals
        
        Args:
            location: City name or "lat,lng"
            specialization: Optional doctor specialization
            radius: Search radius in km
            use_google: Whether to use Google Places API
            db: Database session for local search
        """
        hospitals = []
        user_coords = None
        
        # Try to get coordinates
        if "," in location and location.replace(",", "").replace(".", "").replace("-", "").isdigit():
            # Location is already coordinates
            try:
                lat, lng = map(float, location.split(","))
                user_coords = (lat, lng)
            except:
                pass
        else:
            # Geocode the location
            user_coords = self.get_coordinates_from_location(location)
        
        # Search using Google Places if enabled and coordinates available
        if use_google and user_coords and self.google_maps_api_key:
            hospitals = self.search_google_places(
                user_coords[0],
                user_coords[1],
                radius * 1000,  # Convert km to meters
                specialization
            )
        
        # Fallback to database search
        if not hospitals and db:
            db_hospitals = self.find_hospitals_from_db(db, location, specialization)
            hospitals = [
                {
                    "name": h.name,
                    "address": h.address,
                    "city": h.city,
                    "phone": h.phone,
                    "latitude": h.latitude,
                    "longitude": h.longitude,
                    "specializations": h.specializations,
                    "rating": h.rating,
                    "is_emergency": h.is_emergency,
                    "is_24x7": h.is_24x7,
                }
                for h in db_hospitals
            ]
        
        return {
            "hospitals": hospitals,
            "user_location": location,
            "total": len(hospitals),
            "coordinates": user_coords
        }


# Global instance
hospital_service = HospitalService()