from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import init_db, get_db
from app.routers import auth, chat, doctors, medicines, hospitals

# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    description="Advanced Medical RAG Chatbot with AI-powered health assistance",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Root endpoint
@app.get("/")
async def root():
    return {
        "message": "Medical RAG Chatbot API",
        "version": "1.0.0",
        "docs": "/api/docs",
        "status": "running"
    }


# Health check endpoint
@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    try:
        # Test database connection
        db.execute("SELECT 1")
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"
    
    return {
        "status": "healthy",
        "database": db_status,
        "backend": settings.RAG_BACKEND,
    }


# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])
app.include_router(doctors.router, prefix="/api/doctors", tags=["Doctors"])
app.include_router(medicines.router, prefix="/api/medicines", tags=["Medicines"])
app.include_router(hospitals.router, prefix="/api/hospitals", tags=["Hospitals"])


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error occurred",
            "error": str(exc) if settings.DEBUG else "An error occurred"
        }
    )


# Startup event
@app.on_event("startup")
async def startup_event():
    print("🚀 Starting Medical RAG Chatbot API...")
    print(f"📊 Database: {settings.DATABASE_URL.split('@')[-1]}")
    print(f"🤖 LLM Backend: {settings.RAG_BACKEND.upper()}")
    print(f"🌐 Frontend URL: {settings.FRONTEND_URL}")
    
    # Initialize database
    init_db()
    print("✅ Database initialized")


# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    print("👋 Shutting down Medical RAG Chatbot API...")


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.BACKEND_HOST,
        port=settings.BACKEND_PORT,
        reload=settings.DEBUG,
        log_level="info"
    )