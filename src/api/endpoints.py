"""
API endpoint handlers for treatment analysis.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
import logging
import time
import sys
import os
from typing import List, Tuple

# Add parent directory to path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from .models import AnalysisRequest, AnalysisResponse, TreatmentInsightsModel, TreatmentInsightModel, TimelineStatsModel
from config import load_config

logger = logging.getLogger(__name__)
router = APIRouter()

# Load configuration
config = load_config()


def convert_dataclass_to_pydantic(insights_dataclass) -> TreatmentInsightsModel:
    """Convert TreatmentInsights dataclass to Pydantic model."""
    treatments = []
    for treatment in insights_dataclass.treatments:
        timeline_stats = TimelineStatsModel(
            avg_days=treatment.timeline.get('avg_days'),
            min_days=treatment.timeline.get('min_days'),
            max_days=treatment.timeline.get('max_days'),
            recovery_mentions=treatment.timeline.get('recovery_mentions', 0)
        )
        
        treatment_model = TreatmentInsightModel(
            treatment_name=treatment.treatment_name,
            mention_count=treatment.mention_count,
            positive_sentiment_percentage=treatment.positive_sentiment_percentage,
            negative_sentiment_percentage=treatment.negative_sentiment_percentage,
            neutral_sentiment_percentage=treatment.neutral_sentiment_percentage,
            average_sentiment_score=treatment.average_sentiment_score,
            common_side_effects=treatment.common_side_effects,
            timeline=timeline_stats,
            source_posts=treatment.source_posts
        )
        treatments.append(treatment_model)
    
    return TreatmentInsightsModel(
        condition=insights_dataclass.condition,
        analysis_timestamp=insights_dataclass.analysis_timestamp,
        total_posts_analyzed=insights_dataclass.total_posts_analyzed,
        treatments=treatments,
        overall_side_effects=insights_dataclass.overall_side_effects,
        processing_time_seconds=insights_dataclass.processing_time_seconds
    )


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_condition(request: AnalysisRequest):
    """
    Analyze a medical condition and return treatment insights.
    
    This endpoint orchestrates the complete analysis pipeline:
    1. Validates input medical condition
    2. Fetches Reddit posts using the scraper
    3. Processes posts through NLP pipeline
    4. Aggregates results into treatment insights
    5. Returns structured JSON response
    
    Args:
        request: Analysis request with condition and parameters
        
    Returns:
        AnalysisResponse with treatment insights or error information
    """
    start_time = time.time()
    
    try:
        logger.info(f"Starting analysis for condition: '{request.condition}' (max_posts: {request.max_posts})")
        
        # Step 1: Validate input
        if not request.condition or not request.condition.strip():
            raise HTTPException(status_code=400, detail="Medical condition cannot be empty")
        
        condition = request.condition.strip()
        
        # Step 2: Initialize components
        logger.info("Initializing analysis components...")
        
        # Initialize Reddit scraper
        try:
            from scraper.reddit_scraper import RedditScraper
            reddit_config = config.get("reddit", {})
            
            if not reddit_config.get("client_id") or reddit_config.get("client_id") == "your_reddit_client_id_here":
                raise ValueError("Reddit API credentials not configured. Please set up config/development.yaml")
            
            scraper = RedditScraper(
                client_id=reddit_config["client_id"],
                client_secret=reddit_config["client_secret"],
                user_agent=reddit_config["user_agent"]
            )
            logger.info("Reddit scraper initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Reddit scraper: {e}")
            raise HTTPException(status_code=500, detail=f"Reddit scraper initialization failed: {str(e)}")
        
        # Initialize NLP pipeline
        try:
            from nlp.nlp_pipeline import NLPPipeline
            nlp_pipeline = NLPPipeline(max_workers=4)
            logger.info("NLP pipeline initialized")
        except Exception as e:
            logger.error(f"Failed to initialize NLP pipeline: {e}")
            raise HTTPException(status_code=500, detail=f"NLP pipeline initialization failed: {str(e)}")
        
        # Initialize insight engine
        try:
            from insights.aggregator import InsightEngine
            insight_engine = InsightEngine()
            logger.info("Insight engine initialized")
        except Exception as e:
            logger.error(f"Failed to initialize insight engine: {e}")
            raise HTTPException(status_code=500, detail=f"Insight engine initialization failed: {str(e)}")
        
        # Step 3: Fetch Reddit posts
        logger.info(f"Fetching Reddit posts for condition: {condition}")
        try:
            posts = scraper.fetch_posts(condition, limit=request.max_posts)
            if not posts:
                logger.warning(f"No posts found for condition: {condition}")
                return AnalysisResponse(
                    success=False,
                    error_message=f"No Reddit posts found for condition '{condition}'. Try a different condition or check if Reddit API is accessible.",
                    processing_time=time.time() - start_time
                )
            
            logger.info(f"Successfully fetched {len(posts)} posts")
        except Exception as e:
            logger.error(f"Reddit scraping failed: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to fetch Reddit posts: {str(e)}")
        
        # Step 4: Process through NLP pipeline
        logger.info("Processing posts through NLP pipeline...")
        try:
            # Convert posts to (post_id, text) tuples for NLP processing
            post_data = []
            for post in posts:
                # Combine title and content for analysis
                text = f"{post.title}\n\n{post.content}".strip()
                if text:  # Only process non-empty posts
                    post_data.append((post.id, text))
            
            if not post_data:
                logger.warning("No valid post content found for NLP processing")
                return AnalysisResponse(
                    success=False,
                    error_message="No valid post content found for analysis",
                    processing_time=time.time() - start_time
                )
            
            # Process posts with progress logging
            def progress_callback(completed: int, total: int):
                if completed % 10 == 0 or completed == total:
                    logger.info(f"NLP processing progress: {completed}/{total} posts")
            
            nlp_results, processing_metrics = nlp_pipeline.process_posts(
                post_data, 
                progress_callback=progress_callback
            )
            
            logger.info(f"NLP processing completed: {processing_metrics.successful_posts} successful, "
                       f"{processing_metrics.failed_posts} failed, {processing_metrics.partial_results_posts} partial")
            
            if processing_metrics.successful_posts == 0:
                logger.warning("No posts were successfully processed by NLP pipeline")
                return AnalysisResponse(
                    success=False,
                    error_message="NLP processing failed for all posts. This may indicate issues with text content or NLP components.",
                    processing_time=time.time() - start_time
                )
            
        except Exception as e:
            logger.error(f"NLP processing failed: {e}")
            raise HTTPException(status_code=500, detail=f"NLP processing failed: {str(e)}")
        
        # Step 5: Aggregate insights
        logger.info("Aggregating treatment insights...")
        try:
            insights = insight_engine.aggregate_treatment_insights(nlp_results, condition)
            
            if not insights.treatments:
                logger.warning("No treatments found in analysis")
                return AnalysisResponse(
                    success=False,
                    error_message=f"No treatments were identified for condition '{condition}'. This may indicate the condition is not commonly discussed or uses different terminology.",
                    processing_time=time.time() - start_time
                )
            
            logger.info(f"Analysis completed: found {len(insights.treatments)} treatments")
            
        except Exception as e:
            logger.error(f"Insight aggregation failed: {e}")
            raise HTTPException(status_code=500, detail=f"Insight aggregation failed: {str(e)}")
        
        # Step 6: Convert to Pydantic model and return response
        processing_time = time.time() - start_time
        
        try:
            insights_model = convert_dataclass_to_pydantic(insights)
            
            logger.info(f"Analysis successful for '{condition}': {len(insights.treatments)} treatments, "
                       f"{insights.total_posts_analyzed} posts analyzed in {processing_time:.2f}s")
            
            return AnalysisResponse(
                success=True,
                insights=insights_model,
                processing_time=processing_time
            )
            
        except Exception as e:
            logger.error(f"Response conversion failed: {e}")
            raise HTTPException(status_code=500, detail=f"Response formatting failed: {str(e)}")
        
    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        processing_time = time.time() - start_time
        logger.error(f"Unexpected error in analysis for condition '{request.condition}': {e}")
        
        return AnalysisResponse(
            success=False,
            error_message=f"Unexpected error during analysis: {str(e)}",
            processing_time=processing_time
        )


@router.get("/status")
async def get_api_status():
    """
    Get API status and component health information.
    
    Returns:
        Dictionary with API status and component health
    """
    try:
        # Check NLP components
        from nlp.nlp_pipeline import NLPPipeline
        pipeline = NLPPipeline()
        component_status = pipeline.get_component_status()
        validation_results = pipeline.validate_components()
        
        return {
            "api_status": "healthy",
            "nlp_components": component_status,
            "component_validation": validation_results,
            "timestamp": time.time()
        }
    except Exception as e:
        logger.error(f"Status check failed: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "api_status": "error",
                "error": str(e),
                "timestamp": time.time()
            }
        )