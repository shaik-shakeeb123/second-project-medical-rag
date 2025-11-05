import time
from typing import List, Dict, Any, Tuple
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer
import torch

from app.config import settings
from services.llm_service import LLMService


class RAGService:
    """Enhanced RAG service with multiple LLM backends"""
    
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"🧠 Loading embedding model on {self.device.upper()}")
        
        self.embedding_model = SentenceTransformer(
            settings.EMBEDDING_MODEL,
            device=self.device
        )
        
        self.qdrant_client = QdrantClient(
            url=settings.QDRANT_URL,
            api_key=settings.QDRANT_API_KEY
        )
        
        self.llm_service = LLMService()
    
    def retrieve_context(self, query: str, top_k: int = None) -> Tuple[str, List[Dict]]:
        """
        Retrieve relevant context from vector database
        Returns: (context_text, sources)
        """
        if top_k is None:
            top_k = settings.TOP_K_RESULTS
        
        # Generate query embedding
        query_vector = self.embedding_model.encode(query).tolist()
        
        # Search in Qdrant
        search_results = self.qdrant_client.query_points(
            collection_name=settings.QDRANT_COLLECTION,
            query=query_vector,
            limit=top_k
        )
        
        # Extract context and sources
        context_parts = []
        sources = []
        
        for idx, point in enumerate(search_results.points):
            payload = point.payload
            text = payload.get("text", "")
            
            context_parts.append(f"[Source {idx+1}]: {text}")
            
            sources.append({
                "source": payload.get("source", "Unknown"),
                "title": payload.get("title", "Untitled"),
                "page_num": payload.get("page_num"),
                "chunk_id": payload.get("chunk_id"),
                "score": point.score if hasattr(point, 'score') else None
            })
        
        context_text = "\n\n".join(context_parts)
        return context_text, sources
    
    def generate_answer(
        self,
        query: str,
        context: str,
        backend: str = None
    ) -> str:
        """Generate answer using LLM"""
        if backend is None:
            backend = settings.RAG_BACKEND
        
        prompt = self._build_prompt(query, context)
        answer = self.llm_service.generate(prompt, backend=backend)
        
        return answer
    
    def _build_prompt(self, query: str, context: str) -> str:
        """Build prompt for LLM"""
        return f"""You are an expert medical AI assistant. Your role is to provide accurate, helpful medical information based on the given context.

**Instructions:**
1. Answer the question using ONLY the information from the provided context
2. Be clear, concise, and professional
3. If the context doesn't contain enough information, acknowledge this
4. Always add appropriate medical disclaimers
5. Use bullet points for lists when appropriate
6. Cite sources when mentioning specific information

**Context:**
{context}

**Patient Question:**
{query}

**Your Response:**"""
    
    def query(
        self,
        question: str,
        top_k: int = None,
        backend: str = None
    ) -> Dict[str, Any]:
        """
        Main RAG query function
        Returns complete RAG response with timing
        """
        start_time = time.time()
        
        # Retrieve context
        context, sources = self.retrieve_context(question, top_k)
        
        # Generate answer
        answer = self.generate_answer(question, context, backend)
        
        # Calculate response time
        response_time_ms = int((time.time() - start_time) * 1000)
        
        return {
            "answer": answer,
            "context": context,
            "sources": sources,
            "response_time_ms": response_time_ms,
            "llm_backend": backend or settings.RAG_BACKEND
        }


# Global instance
rag_service = RAGService()