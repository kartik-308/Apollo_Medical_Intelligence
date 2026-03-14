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

from .models import AnalysisRequest, AnalysisResponse, TreatmentInsightsModel, TreatmentInsightModel, TimelineStatsModel, SymptomRequest, SymptomResponse
from config import load_config

logger = logging.getLogger(__name__)
router = APIRouter()

# Load configuration
config = load_config()


def convert_dataclass_to_pydantic(insights_dataclass, credibility_scores=None) -> TreatmentInsightsModel:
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

    # Build credibility summary if scores available
    credibility_summary = None
    if credibility_scores:
        from insights.credibility import summarize_credibility
        from .models import CredibilitySummaryModel
        summary = summarize_credibility(credibility_scores)
        credibility_summary = CredibilitySummaryModel(**summary)

    return TreatmentInsightsModel(
        condition=insights_dataclass.condition,
        analysis_timestamp=insights_dataclass.analysis_timestamp,
        total_posts_analyzed=insights_dataclass.total_posts_analyzed,
        treatments=treatments,
        overall_side_effects=insights_dataclass.overall_side_effects,
        processing_time_seconds=insights_dataclass.processing_time_seconds,
        credibility_summary=credibility_summary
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
        
        # Initialize Reddit scraper (uses public JSON API, no credentials needed)
        try:
            from scraper.reddit_scraper import RedditScraper
            reddit_config = config.get("reddit", {})
            scraper = RedditScraper(
                client_id=reddit_config.get("client_id", ""),
                client_secret=reddit_config.get("client_secret", ""),
                user_agent=reddit_config.get("user_agent", "apollo-prototype:v1.0")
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
        
        # Step 3: Fetch from Reddit + PubMed
        post_data = []
        credibility_scores = []

        # Reddit
        logger.info(f"Fetching Reddit posts for: {condition}")
        try:
            from insights.credibility import score_reddit, score_pubmed, summarize_credibility
            reddit_limit = max(10, request.max_posts - 50)
            posts = scraper.fetch_posts(condition, limit=reddit_limit)
            for post in posts:
                text = f"{post.title}\n\n{post.content}".strip()
                if text:
                    post_data.append((post.id, text))
                    credibility_scores.append(score_reddit(post))
            logger.info(f"Reddit: {len(posts)} posts")
        except Exception as e:
            logger.warning(f"Reddit scraping failed (continuing): {e}")

        # PubMed
        logger.info(f"Fetching PubMed articles for: {condition}")
        try:
            from scraper.pubmed_scraper import PubMedScraper
            pubmed = PubMedScraper()
            articles = pubmed.fetch_articles(condition, limit=50)
            for article in articles:
                text = f"{article.title}\n\n{article.content}".strip()
                if text:
                    post_data.append((article.id, text))
                    credibility_scores.append(score_pubmed(article))
            logger.info(f"PubMed: {len(articles)} articles")
        except Exception as e:
            logger.warning(f"PubMed scraping failed (continuing): {e}")

        if not post_data:
            return AnalysisResponse(
                success=False,
                error_message=f"No data found for '{condition}' from Reddit or PubMed.",
                processing_time=time.time() - start_time
            )

        logger.info(f"Total documents to process: {len(post_data)}")

        # Step 4: Process through NLP pipeline
        logger.info("Processing posts through NLP pipeline...")
        try:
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
            insights_model = convert_dataclass_to_pydantic(insights, credibility_scores)
            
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


@router.post("/symptoms", response_model=SymptomResponse)
async def predict_from_symptoms(request: SymptomRequest):
    """
    Predict likely diseases from a list of symptoms with optional demographic context.
    Returns ranked predictions with confidence scores.
    """
    try:
        from .symptom_engine import predict_diseases

        if not request.symptoms:
            return SymptomResponse(success=False, error_message="Please provide at least one symptom.")

        predictions = predict_diseases(
            symptoms=request.symptoms,
            age=request.age,
            gender=request.gender,
            duration_weeks=request.duration_weeks,
        )

        if not predictions:
            return SymptomResponse(success=False, error_message="No matching conditions found. Try adding more specific symptoms.")

        return SymptomResponse(success=True, predictions=predictions)

    except Exception as e:
        logger.error(f"Symptom prediction error: {e}")
        return SymptomResponse(success=False, error_message=str(e))
