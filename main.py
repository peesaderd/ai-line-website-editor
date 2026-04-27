"""Main FastAPI Application"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.config import get_settings
from src.bot.line_gateway import router as line_router
from src.api.routes import users_router, websites_router, commands_router, audit_router

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Privacy-First AI Agent for LINE-based Website Content Editing"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(line_router)
app.include_router(users_router, prefix="/api/v1")
app.include_router(websites_router, prefix="/api/v1")
app.include_router(commands_router, prefix="/api/v1")
app.include_router(audit_router, prefix="/api/v1")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    from src.agent.llm.ollama_client import OllamaClient
    
    llm = OllamaClient()
    ollama_healthy = llm.check_health()
    
    return {
        "status": "healthy" if ollama_healthy else "degraded",
        "services": {
            "api": "up",
            "ollama": "up" if ollama_healthy else "down"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )