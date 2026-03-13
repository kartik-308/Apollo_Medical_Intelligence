#!/usr/bin/env python3
"""
Demo mode API server that returns mock data for testing the dashboard.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import uvicorn

app = FastAPI(
    title="Apollo Treatment Intelligence API (Demo Mode)",
    description="Demo API with mock data for testing the dashboard",
    version="1.0.0-demo"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "apollo-api-demo",
        "timestamp": datetime.now(),
        "mode": "demo"
    }

@app.post("/api/v1/analyze")
async def analyze_condition_demo(request: dict):
    """Demo analyze endpoint with mock data."""
    condition = request.get("condition", "Unknown")
    
    # Mock treatment insights data
    mock_insights = {
        "condition": condition,
        "analysis_timestamp": datetime.now().isoformat(),
        "total_posts_analyzed": 25,
        "treatments": {
            "metformin": {
                "mentions": 8,
                "positive_sentiment_percentage": 62.5,
                "negative_sentiment_percentage": 25.0,
                "neutral_sentiment_percentage": 12.5,
                "average_sentiment_score": 0.3,
                "common_side_effects": [["nausea", 3], ["diarrhea", 2]],
                "timeline": {
                    "avg_days": 90,
                    "min_days": 30,
                    "max_days": 180,
                    "recovery_mentions": 5
                },
                "sources": [
                    "reddit.com/r/PCOS/post_1",
                    "reddit.com/r/diabetes/post_2",
                    "reddit.com/r/medical/post_3"
                ]
            },
            "inositol": {
                "mentions": 5,
                "positive_sentiment_percentage": 80.0,
                "negative_sentiment_percentage": 10.0,
                "neutral_sentiment_percentage": 10.0,
                "average_sentiment_score": 0.6,
                "common_side_effects": [["mild nausea", 1]],
                "timeline": {
                    "avg_days": 60,
                    "min_days": 30,
                    "max_days": 120,
                    "recovery_mentions": 3
                },
                "sources": [
                    "reddit.com/r/PCOS/post_4",
                    "reddit.com/r/supplements/post_5"
                ]
            },
            "birth_control": {
                "mentions": 3,
                "positive_sentiment_percentage": 33.3,
                "negative_sentiment_percentage": 50.0,
                "neutral_sentiment_percentage": 16.7,
                "average_sentiment_score": -0.1,
                "common_side_effects": [["mood changes", 2], ["weight gain", 1]],
                "timeline": {
                    "avg_days": 45,
                    "min_days": 30,
                    "max_days": 60,
                    "recovery_mentions": 2
                },
                "sources": [
                    "reddit.com/r/PCOS/post_6"
                ]
            }
        },
        "overall_side_effects": [
            ["nausea", 4],
            ["mood changes", 2], 
            ["diarrhea", 2],
            ["weight gain", 1]
        ],
        "processing_time_seconds": 2.5
    }
    
    return {
        "success": True,
        "insights": mock_insights,
        "processing_time": 2.5,
        "demo_mode": True
    }

@app.get("/api/v1/status")
async def get_status():
    """Status endpoint."""
    return {
        "api_status": "healthy",
        "mode": "demo",
        "timestamp": datetime.now().timestamp()
    }

if __name__ == "__main__":
    print("🎭 Starting Apollo API in DEMO MODE...")
    print("📍 API will be available at: http://localhost:8000")
    print("🎯 This uses mock data - no Reddit API required!")
    print("💡 Start the dashboard with: python dashboard_launcher.py")
    
    uvicorn.run(app, host="localhost", port=8000)