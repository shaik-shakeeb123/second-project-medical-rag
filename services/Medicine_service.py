import json
import requests
from typing import List, Dict, Optional
from services.llm_service import llm_service


class MedicineService:
    """Service for suggesting medicines and providing drug information"""
    
    # Common symptom-to-OTC medicine mapping (for reference only)
    OTC_MEDICINE_MAP = {
        "headache": ["Paracetamol", "Ibuprofen", "Aspirin"],
        "fever": ["Paracetamol", "Acetaminophen", "Ibuprofen"],
        "cold": ["Cetirizine", "Diphenhydramine", "Pseudoephedrine"],
        "cough": ["Dextromethorphan", "Guaifenesin", "Honey"],
        "pain": ["Paracetamol", "Ibuprofen", "Naproxen"],
        "allergy": ["Cetirizine", "Loratadine", "Fexofenadine"],
        "acidity": ["Omeprazole", "Pantoprazole", "Ranitidine"],
        "diarrhea": ["Loperamide", "ORS", "Probiotics"],
        "constipation": ["Isabgol", "Lactulose", "Bisacodyl"],
    }
    
    def search_openfda(self, medicine_name: str) -> Optional[Dict]:
        """Search OpenFDA database for medicine information"""
        try:
            # OpenFDA Drug API
            url = "https://api.fda.gov/drug/label.json"
            params = {
                "search": f'openfda.brand_name:"{medicine_name}" OR openfda.generic_name:"{medicine_name}"',
                "limit": 1
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("results"):
                    result = data["results"][0]
                    return {
                        "brand_name": result.get("openfda", {}).get("brand_name", []),
                        "generic_name": result.get("openfda", {}).get("generic_name", []),
                        "manufacturer": result.get("openfda", {}).get("manufacturer_name", []),
                        "purpose": result.get("purpose", []),
                        "indications": result.get("indications_and_usage", []),
                        "warnings": result.get("warnings", []),
                        "dosage": result.get("dosage_and_administration", []),
                    }
        except Exception as e:
            print(f"⚠️ OpenFDA search failed: {e}")
        
        return None
    
    def suggest_medicines_llm(
        self,
        query: str,
        context: str = "",
        backend: str = "openai"
    ) -> List[Dict]:
        """LLM-based medicine suggestion with strong safety warnings"""
        prompt = f"""You are a medical AI assistant. Based on the query and medical context, suggest appropriate over-the-counter (OTC) medicines or general treatment recommendations.

Query: {query}

Context: {context[:500]}

IMPORTANT INSTRUCTIONS:
1. Only suggest common, safe, over-the-counter medicines
2. NEVER suggest prescription medications without doctor consultation
3. Always emphasize consulting a healthcare professional
4. Include generic names
5. Mention common side effects
6. Add appropriate warnings

Provide response as JSON array:
[
  {{
    "name": "Medicine Name (Generic)",
    "generic_name": "Generic Name",
    "uses": "What it treats",
    "description": "Brief description",
    "precautions": "Important warnings",
    "side_effects": ["Side effect 1", "Side effect 2"],
    "confidence": 75,
    "is_otc": true,
    "consultation_required": false
  }}
]

Suggest 2-4 medicines maximum. If prescription medicine is needed, indicate consultation_required: true."""
        
        try:
            response = llm_service.generate_structured(prompt, backend=backend)
            medicines = json.loads(response)
            
            if isinstance(medicines, list):
                # Add safety disclaimer to each
                for med in medicines:
                    if not med.get("precautions"):
                        med["precautions"] = "Consult a doctor before taking any medication."
                
                return medicines
        except Exception as e:
            print(f"⚠️ Medicine LLM suggestion failed: {e}")
        
        return []
    
    def suggest_medicines_rule_based(self, query: str) -> List[Dict]:
        """Rule-based OTC medicine suggestion"""
        query_lower = query.lower()
        suggestions = []
        
        for symptom, medicines in self.OTC_MEDICINE_MAP.items():
            if symptom in query_lower:
                for med in medicines:
                    suggestions.append({
                        "name": med,
                        "generic_name": med,
                        "uses": f"Commonly used for {symptom}",
                        "description": f"Over-the-counter medicine for {symptom}",
                        "precautions": "Read label carefully. Consult doctor if symptoms persist.",
                        "side_effects": ["Possible allergic reactions", "Individual side effects vary"],
                        "confidence": 70,
                        "is_otc": True,
                        "consultation_required": False
                    })
        
        return suggestions[:4]  # Return max 4
    
    def get_medicine_details(self, medicine_name: str) -> Optional[Dict]:
        """Get detailed information about a specific medicine"""
        # Try OpenFDA first
        fda_data = self.search_openfda(medicine_name)
        
        if fda_data:
            return {
                "name": medicine_name,
                "brand_names": fda_data.get("brand_name", []),
                "generic_name": fda_data.get("generic_name", []),
                "manufacturer": fda_data.get("manufacturer", []),
                "uses": fda_data.get("indications", []),
                "warnings": fda_data.get("warnings", []),
                "dosage": fda_data.get("dosage", []),
                "source": "FDA"
            }
        
        # Fallback to LLM
        try:
            prompt = f"""Provide detailed information about the medicine: {medicine_name}

Include:
- Generic name
- Common brand names
- Uses and indications
- Side effects
- Precautions and warnings
- Typical dosage (general info only)

Format as JSON:
{{
  "name": "{medicine_name}",
  "generic_name": "",
  "brand_names": [],
  "uses": "",
  "side_effects": [],
  "precautions": "",
  "dosage_info": "",
  "source": "AI-generated"
}}"""
            
            response = llm_service.generate_structured(prompt)
            return json.loads(response)
        except Exception as e:
            print(f"⚠️ Medicine details lookup failed: {e}")
        
        return None
    
    def suggest_medicines(
        self,
        query: str,
        context: str = "",
        method: str = "llm",
        backend: str = "openai"
    ) -> Dict:
        """
        Main method to suggest medicines
        method: 'rule_based', 'llm'
        """
        if method == "rule_based":
            medicines = self.suggest_medicines_rule_based(query)
        else:  # llm
            medicines = self.suggest_medicines_llm(query, context, backend)
            
            # Fallback to rule-based if LLM fails
            if not medicines:
                medicines = self.suggest_medicines_rule_based(query)
        
        return {
            "medicines": medicines,
            "query": query,
            "disclaimer": "⚠️ IMPORTANT: This is AI-generated information for educational purposes only. Always consult a qualified healthcare professional before taking any medication. Never self-medicate for serious conditions."
        }


# Global instance
medicine_service = MedicineService()