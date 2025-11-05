import base64
import tempfile
import os
from typing import Optional
import speech_recognition as sr


class VoiceService:
    """Service for voice recognition using speech_recognition library"""
    
    def __init__(self):
        self.recognizer = sr.Recognizer()
        # Adjust for ambient noise
        self.recognizer.energy_threshold = 4000
        self.recognizer.dynamic_energy_threshold = True
    
    def transcribe_from_base64(self, audio_base64: str, language: str = "en-US") -> Optional[str]:
        """
        Transcribe audio from base64 encoded data
        
        Args:
            audio_base64: Base64 encoded audio data (WAV format)
            language: Language code (e.g., 'en-US', 'hi-IN')
        
        Returns:
            Transcribed text or None if failed
        """
        try:
            # Decode base64 audio
            audio_data = base64.b64decode(audio_base64)
            
            # Save to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp_file:
                tmp_file.write(audio_data)
                tmp_path = tmp_file.name
            
            try:
                # Transcribe
                text = self.transcribe_from_file(tmp_path, language)
                return text
            finally:
                # Clean up temp file
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
        
        except Exception as e:
            print(f"⚠️ Base64 transcription failed: {e}")
            return None
    
    def transcribe_from_file(self, audio_path: str, language: str = "en-US") -> Optional[str]:
        """
        Transcribe audio from file
        
        Args:
            audio_path: Path to audio file (WAV, FLAC, etc.)
            language: Language code
        
        Returns:
            Transcribed text or None if failed
        """
        try:
            with sr.AudioFile(audio_path) as source:
                # Adjust for ambient noise
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                
                # Record audio
                audio = self.recognizer.record(source)
            
            # Try Google Speech Recognition (free)
            try:
                text = self.recognizer.recognize_google(audio, language=language)
                return text
            except sr.UnknownValueError:
                print("⚠️ Could not understand audio")
                return None
            except sr.RequestError as e:
                print(f"⚠️ Google Speech Recognition error: {e}")
                return None
        
        except Exception as e:
            print(f"⚠️ File transcription failed: {e}")
            return None
    
    def transcribe_from_microphone(
        self,
        duration: int = 5,
        language: str = "en-US"
    ) -> Optional[str]:
        """
        Transcribe audio from microphone (for server-side use)
        
        Args:
            duration: Recording duration in seconds
            language: Language code
        
        Returns:
            Transcribed text or None if failed
        """
        try:
            with sr.Microphone() as source:
                print(f"🎤 Listening for {duration} seconds...")
                
                # Adjust for ambient noise
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                
                # Record audio
                audio = self.recognizer.listen(source, timeout=duration)
            
            # Transcribe
            try:
                text = self.recognizer.recognize_google(audio, language=language)
                return text
            except sr.UnknownValueError:
                print("⚠️ Could not understand audio")
                return None
            except sr.RequestError as e:
                print(f"⚠️ Google Speech Recognition error: {e}")
                return None
        
        except Exception as e:
            print(f"⚠️ Microphone transcription failed: {e}")
            return None
    
    def get_supported_languages(self) -> list:
        """Get list of commonly supported languages"""
        return [
            {"code": "en-US", "name": "English (US)"},
            {"code": "en-GB", "name": "English (UK)"},
            {"code": "en-IN", "name": "English (India)"},
            {"code": "hi-IN", "name": "Hindi (India)"},
            {"code": "es-ES", "name": "Spanish (Spain)"},
            {"code": "fr-FR", "name": "French (France)"},
            {"code": "de-DE", "name": "German (Germany)"},
            {"code": "zh-CN", "name": "Chinese (Mandarin)"},
            {"code": "ja-JP", "name": "Japanese (Japan)"},
            {"code": "ko-KR", "name": "Korean (Korea)"},
        ]


# Global instance
voice_service = VoiceService()