import json
from typing import List, Dict
from services.llm_service import llm_service


class DoctorService:
    """Service for suggesting doctor specializations"""
    
    # Comprehensive keyword-to-specialization mapping
    SPECIALIZATION_MAP = {
        # General
        "fever": {"specialty": "General Physician", "confidence": 75},
        "cold": {"specialty": "General Physician", "confidence": 70},
        "flu": {"specialty": "General Physician", "confidence": 70},
        "fatigue": {"specialty": "General Physician", "confidence": 65},
        
        # Cardiology
        "chest pain": {"specialty": "Cardiologist", "confidence": 85},
        "heart": {"specialty": "Cardiologist", "confidence": 80},
        "blood pressure": {"specialty": "Cardiologist", "confidence": 75},
        "hypertension": {"specialty": "Cardiologist", "confidence": 85},
        "palpitation": {"specialty": "Cardiologist", "confidence": 80},
        
        # Pulmonology
        "breath": {"specialty": "Pulmonologist", "confidence": 80},
        "asthma": {"specialty": "Pulmonologist", "confidence": 90},
        "cough": {"specialty": "Pulmonologist", "confidence": 75},
        "lung": {"specialty": "Pulmonologist", "confidence": 85},
        "pneumonia": {"specialty": "Pulmonologist", "confidence": 90},
        
        # Dermatology
        "skin": {"specialty": "Dermatologist", "confidence": 80},
        "rash": {"specialty": "Dermatologist", "confidence": 85},
        "acne": {"specialty": "Dermatologist", "confidence": 90},
        "eczema": {"specialty": "Dermatologist", "confidence": 90},
        "psoriasis": {"specialty": "Dermatologist", "confidence": 90},
        
        # Orthopedics
        "bone": {"specialty": "Orthopedic Surgeon", "confidence": 80},
        "fracture": {"specialty": "Orthopedic Surgeon", "confidence": 95},
        "joint": {"specialty": "Orthopedic Surgeon", "confidence": 80},
        "arthritis": {"specialty": "Orthopedic Surgeon", "confidence": 85},
        "back pain": {"specialty": "Orthopedic Surgeon", "confidence": 75},
        
        # Neurology
        "headache": {"specialty": "Neurologist", "confidence": 70},
        "migraine": {"specialty": "Neurologist", "confidence": 90},
        "seizure": {"specialty": "Neurologist", "confidence": 95},
        "stroke": {"specialty": "Neurologist", "confidence": 95},
        "memory": {"specialty": "Neurologist", "confidence": 75},
        
        # Gastroenterology
        "stomach": {"specialty": "Gastroenterologist", "confidence": 80},
        "digestion": {"specialty": "Gastroenterologist", "confidence": 80},
        "diarrhea": {"specialty": "Gastroenterologist", "confidence": 75},
        "constipation": {"specialty": "Gastroenterologist", "confidence": 75},
        "ulcer": {"specialty": "Gastroenterologist", "confidence": 90},
        
        # Endocrinology
        "diabetes": {"specialty": "Endocrinologist", "confidence": 95},
        "thyroid": {"specialty": "Endocrinologist", "confidence": 90},
        "hormone": {"specialty": "Endocrinologist", "confidence": 85},
        
        # ENT
        "ear": {"specialty": "ENT Specialist", "confidence": 85},
        "nose": {"specialty": "ENT Specialist", "confidence": 85},
        "throat": {"specialty": "ENT Specialist", "confidence": 85},
        "hearing": {"specialty": "ENT Specialist", "confidence": 85},
        "sinus": {"specialty": "ENT Specialist", "confidence": 85},
        
        # Ophthalmology
        "eye": {"specialty": "Ophthalmologist", "confidence": 90},
        "vision": {"specialty": "Ophthalmologist", "confidence": 85},
        "blind": {"specialty": "Ophthalmologist", "confidence": 90},
        
        # Gynecology
        "pregnancy": {"specialty": "Obstetrician-Gynecologist", "confidence": 95},
        "menstrual": {"specialty": "Obstetrician-Gynecologist", "confidence": 90},
        "ovarian": {"specialty": "Obstetrician-Gynecologist", "confidence": 90},
        
        # Urology
        "kidney": {"specialty": "Urologist / Nephrologist", "confidence": 85},
        "bladder": {"specialty": "Urologist", "confidence": 90},
        "prostate": {"specialty": "Urologist", "confidence": 95},
        
        # Psychiatry
        "depression": {"specialty": "Psychiatrist", "confidence": 90},
        "anxiety": {"specialty": "Psychiatrist", "confidence": 90},
        "mental": {"specialty": "Psychiatrist", "confidence": 85},
        
        # Oncology
        "cancer": {"specialty": "Oncologist", "confidence": 95},
        "tumor": {"specialty": "Oncologist", "confidence": 90},
        "chemotherapy": {"specialty": "Oncologist", "confidence": 95},
    }
    
    def suggest_specialists_rule_based(self, query: str, context: str = "") -> List[Dict]:
        """Rule-based doctor specialization suggestion"""
        query_lower = query.lower()
        combined_text = f"{query_lower} {context.lower()}"
        
        found_specialties = {}
        
        for keyword, spec_info in self.SPECIALIZATION_MAP.items():
            if keyword in combined_text:
                specialty = spec_info["specialty"]
                confidence = spec_info["confidence"]
                
                if specialty not in found_specialties:
                    found_specialties[specialty] = {
                        "name": specialty,
                        "confidence": confidence,
                        "reason": f"Detected keyword: '{keyword}'",
                        "keywords_matched": [keyword]
                    }
                else:
                    # Increase confidence if multiple keywords match
                    found_specialties[specialty]["confidence"] = min(
                        95,
                        found_specialties[specialty]["confidence"] + 5
                    )
                    found_specialties[specialty]["keywords_matched"].append(keyword)
        
        if not found_specialties:
            return [{
                "name": "General Physician",
                "confidence": 50,
                "reason": "No specific symptoms detected. Start with a general consultation.",
                "keywords_matched": []
            }]
        
        # Sort by confidence
        results = sorted(
            found_specialties.values(),
            key=lambda x: x["confidence"],
            reverse=True
        )
        
        return results[:3]  # Return top 3
    
    def suggest_specialists_llm(self, query: str, context: str = "", backend: str = "openai") -> List[Dict]:
        """LLM-based doctor specialization suggestion"""
        prompt = f"""Based on the following medical query and context, suggest the most appropriate medical specializations.

Query: {query}

Context: {context[:500]}

Provide your answer as a JSON array with this structure:
[
  {{
    "name": "Specialization Name",
    "confidence": 85,
    "reason": "Why this specialization",
    "description": "Brief description of when to see this specialist"
  }}
]

Important:
- Suggest 1-3 most relevant specializations
- Confidence should be 0-100
- Be specific and practical
- Consider emergency vs non-emergency situations"""
        
        try:
            response = llm_service.generate_structured(prompt, backend=backend)
            specialists = json.loads(response)
            
            # Validate structure
            if isinstance(specialists, list) and len(specialists) > 0:
                return specialists
        except Exception as e:
            print(f"⚠️ LLM suggestion failed: {e}")
        
        # Fallback to rule-based
        return self.suggest_specialists_rule_based(query, context)
    
    def suggest_specialists(
        self,
        query: str,
        context: str = "",
        method: str = "hybrid",
        backend: str = "openai"
    ) -> Dict:
        """
        Main method to suggest specialists
        method: 'rule_based', 'llm', or 'hybrid'
        """
        if method == "rule_based":
            specialties = self.suggest_specialists_rule_based(query, context)
        elif method == "llm":
            specialties = self.suggest_specialists_llm(query, context, backend)
        else:  # hybrid
            # Get both and merge
            rule_results = self.suggest_specialists_rule_based(query, context)
            llm_results = self.suggest_specialists_llm(query, context, backend)
            
            # Merge and deduplicate
            specialty_map = {}
            for spec in rule_results + llm_results:
                name = spec["name"]
                if name not in specialty_map:
                    specialty_map[name] = spec
                else:
                    # Average confidence
                    specialty_map[name]["confidence"] = (
                        specialty_map[name]["confidence"] + spec["confidence"]
                    ) // 2
            
            specialties = sorted(
                specialty_map.values(),
                key=lambda x: x["confidence"],
                reverse=True
            )[:3]
        
        return {
            "specialities": specialties,
            "query": query
        }


# Global instance
doctor_service = DoctorService()