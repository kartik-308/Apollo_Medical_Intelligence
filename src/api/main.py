"""
FastAPI application main module.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import logging
import sys
import os
from datetime import datetime

# Add parent directory to path for config import
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import load_config, setup_logging

from .endpoints import router
from .models import HealthResponse

# Load configuration and setup logging
config = load_config()
setup_logging(config)
logger = logging.getLogger(__name__)

# Create FastAPI application
app = FastAPI(
    title="Apollo Treatment Intelligence API",
    description="API for analyzing patient discussions and extracting treatment insights",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Get CORS origins from config
cors_origins = config.get("api", {}).get("cors_origins", [
    "http://localhost:8501",
    "http://127.0.0.1:8501",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "null",  # file:// origin
    "*"
])

# Add CORS middleware for dashboard integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api/v1")

# Serve frontend static files
_frontend_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'frontend')
_frontend_dir = os.path.abspath(_frontend_dir)
if os.path.isdir(_frontend_dir):
    @app.get("/")
    async def serve_index():
        return FileResponse(os.path.join(_frontend_dir, "index.html"), headers={"Cache-Control": "no-store"})

    @app.get("/app.js")
    async def serve_js():
        return FileResponse(os.path.join(_frontend_dir, "app.js"), headers={"Cache-Control": "no-store"})

    @app.get("/style.css")
    async def serve_css():
        return FileResponse(os.path.join(_frontend_dir, "style.css"), headers={"Cache-Control": "no-store"})


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint for system monitoring."""
    # Check component health
    components = {}
    
    try:
        # Test NLP pipeline components
        from nlp.nlp_pipeline import NLPPipeline
        pipeline = NLPPipeline()
        component_status = pipeline.get_component_status()
        components["nlp_components"] = component_status
        components["nlp_status"] = "healthy" if any(component_status.values()) else "degraded"
    except Exception as e:
        components["nlp_components"] = {}
        components["nlp_status"] = f"error: {str(e)}"
    
    try:
        # Test Reddit scraper
        from scraper.reddit_scraper import RedditScraper
        reddit_config = config.get("reddit", {})
        scraper = RedditScraper(
            client_id=reddit_config.get("client_id", ""),
            client_secret=reddit_config.get("client_secret", ""),
            user_agent=reddit_config.get("user_agent", "")
        )
        components["reddit_scraper"] = "healthy"
    except Exception as e:
        components["reddit_scraper"] = f"error: {str(e)}"
    
    try:
        # Test insight engine
        from insights.aggregator import InsightEngine
        engine = InsightEngine()
        components["insight_engine"] = "healthy"
    except Exception as e:
        components["insight_engine"] = f"error: {str(e)}"
    
    # Determine overall status
    has_errors = any("error:" in str(status) for status in components.values())
    overall_status = "degraded" if has_errors else "healthy"
    
    return HealthResponse(
        status=overall_status,
        service="apollo-api",
        timestamp=datetime.now(),
        components=components
    )


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup."""
    logger.info("Apollo API starting up...")
    logger.info(f"CORS origins configured: {cors_origins}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on application shutdown."""
    logger.info("Apollo API shutting down...")


if __name__ == "__main__":
    import uvicorn
    api_config = config.get("api", {})
    uvicorn.run(
        app, 
        host=api_config.get("host", "0.0.0.0"), 
        port=api_config.get("port", 8000),
        log_level=config.get("logging", {}).get("level", "info").lower()
    )