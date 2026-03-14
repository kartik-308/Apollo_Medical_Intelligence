"""
Pydantic models for API request and response schemas.
"""

from typing import List, Optional, Tuple, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class AnalysisRequest(BaseModel):
    """Request model for treatment analysis."""
    condition: str = Field(..., description="Medical condition to analyze", min_length=1, max_length=100)
    max_posts: int = Field(200, description="Maximum number of posts to analyze", ge=1, le=1000)
    refresh_cache: bool = Field(False, description="Whether to refresh cached data")


class TimelineStatsModel(BaseModel):
    """Model for timeline statistics."""
    avg_days: Optional[int] = None
    min_days: Optional[int] = None
    max_days: Optional[int] = None
    recovery_mentions: int = 0


class TreatmentInsightModel(BaseModel):
    """Model for individual treatment insights."""
    treatment_name: str
    mention_count: int
    positive_sentiment_percentage: float
    negative_sentiment_percentage: float
    neutral_sentiment_percentage: float
    average_sentiment_score: float
    common_side_effects: List[Tuple[str, int]]
    timeline: TimelineStatsModel
    source_posts: List[str]


class CredibilitySummaryModel(BaseModel):
    """Credibility comparison between sources."""
    reddit: dict
    pubmed: dict
    recommendation: str


class TreatmentInsightsModel(BaseModel):
    """Model for complete treatment insights response."""
    condition: str
    analysis_timestamp: datetime
    total_posts_analyzed: int
    treatments: List[TreatmentInsightModel]
    overall_side_effects: List[Tuple[str, int]]
    processing_time_seconds: float
    credibility_summary: Optional[CredibilitySummaryModel] = None


class AnalysisResponse(BaseModel):
    """Response model for treatment analysis."""
    success: bool
    insights: Optional[TreatmentInsightsModel] = None
    error_message: Optional[str] = None
    processing_time: float


class HealthResponse(BaseModel):
    """Response model for health check endpoint."""
    status: str
    service: str
    timestamp: datetime
    components: Dict[str, Any]


class SymptomRequest(BaseModel):
    symptoms: List[str] = Field(..., min_length=1)
    age: Optional[int] = Field(None, ge=1, le=120)
    gender: Optional[str] = None
    duration_weeks: Optional[int] = Field(None, ge=0)


class DiseasePrediction(BaseModel):
    disease: str
    confidence: float
    matched_symptoms: List[str]
    description: str
    symptom_count: int


class SymptomResponse(BaseModel):
    success: bool
    predictions: List[DiseasePrediction] = []
    error_message: Optional[str] = None