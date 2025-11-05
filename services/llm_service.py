import requests
from typing import Optional
from openai import OpenAI
import google.generativeai as genai

from app.config import settings


class LLMService:
    """Multi-backend LLM service supporting OpenAI, Groq, Gemini, Ollama"""
    
    def __init__(self):
        # Initialize OpenAI
        if settings.OPENAI_API_KEY:
            self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
        else:
            self.openai_client = None
        
        # Initialize Gemini
        if settings.GEMINI_API_KEY:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self.gemini_model = genai.GenerativeModel('gemini-1.5-flash')
        else:
            self.gemini_model = None
    
    def generate(self, prompt: str, backend: str = "openai", **kwargs) -> str:
        """Generate response from specified LLM backend"""
        backend = backend.lower()
        
        if backend == "openai":
            return self._generate_openai(prompt, **kwargs)
        elif backend == "groq":
            return self._generate_groq(prompt, **kwargs)
        elif backend == "gemini":
            return self._generate_gemini(prompt, **kwargs)
        elif backend == "ollama":
            return self._generate_ollama(prompt, **kwargs)
        else:
            raise ValueError(f"Unknown backend: {backend}")
    
    def _generate_openai(self, prompt: str, **kwargs) -> str:
        """Generate using OpenAI API"""
        if not self.openai_client:
            raise RuntimeError("OpenAI API key not configured")
        
        model = kwargs.get("model", "gpt-4o-mini")
        temperature = kwargs.get("temperature", 0.0)
        max_tokens = kwargs.get("max_tokens", 1000)
        
        response = self.openai_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        
        return response.choices[0].message.content
    
    def _generate_groq(self, prompt: str, **kwargs) -> str:
        """Generate using Groq API"""
        if not settings.GROQ_API_KEY:
            raise RuntimeError("Groq API key not configured")
        
        model = kwargs.get("model", "mixtral-8x7b-32768")
        
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": kwargs.get("temperature", 0.0),
                "max_tokens": kwargs.get("max_tokens", 1000),
            },
            timeout=60,
        )
        
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    
    def _generate_gemini(self, prompt: str, **kwargs) -> str:
        """Generate using Google Gemini API"""
        if not self.gemini_model:
            raise RuntimeError("Gemini API key not configured")
        
        response = self.gemini_model.generate_content(prompt)
        return response.text
    
    def _generate_ollama(self, prompt: str, **kwargs) -> str:
        """Generate using local Ollama"""
        model = kwargs.get("model", "llama3")
        
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
            },
            timeout=60,
        )
        
        response.raise_for_status()
        return response.json()["response"]
    
    def generate_structured(
        self,
        prompt: str,
        backend: str = "openai",
        response_format: str = "json",
        **kwargs
    ) -> str:
        """Generate structured output (JSON, etc.)"""
        if response_format == "json":
            prompt = f"{prompt}\n\nIMPORTANT: Respond ONLY with valid JSON, no additional text."
        
        return self.generate(prompt, backend, **kwargs)


# Global instance
llm_service = LLMService()