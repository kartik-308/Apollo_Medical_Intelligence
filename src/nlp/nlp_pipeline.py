"""
NLP pipeline orchestrator for coordinating all extraction components.
"""

from typing import List, Dict, Any, Optional, Tuple
import logging
import time
import sys
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
import traceback

from .treatment_extractor import TreatmentExtractor
from .sentiment_analyzer import SentimentAnalyzer
from .side_effect_extractor import SideEffectExtractor
from .timeline_extractor import TimelineExtractor

# Handle imports for both direct execution and module import
try:
    from ..data.models import TreatmentMention, SentimentScore, SideEffectMention, TimelineMention, NLPResult, ProcessingMetrics
except ImportError:
    # Add src to path for direct execution
    current_dir = os.path.dirname(os.path.abspath(__file__))
    src_dir = os.path.dirname(current_dir)
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
    from data.models import TreatmentMention, SentimentScore, SideEffectMention, TimelineMention, NLPResult, ProcessingMetrics

logger = logging.getLogger(__name__)


class NLPPipeline:
    """
    Orchestrates all NLP processing components with parallel processing and error handling.
    
    Coordinates treatment extraction, sentiment analysis, side effect extraction,
    and timeline extraction for Reddit posts with graceful degradation.
    """
    
    def __init__(self, max_workers: int = 4):
        """
        Initialize NLP pipeline with all components.
        
        Args:
            max_workers: Maximum number of worker threads for parallel processing
        """
        self.max_workers = max_workers
        self._initialize_components()
        logger.info(f"NLP Pipeline initialized with {max_workers} workers")
    
    def _initialize_components(self):
        """Initialize all NLP components with error handling."""
        self.components = {}
        self.component_status = {}
        
        # Initialize treatment extractor
        try:
            self.components['treatment'] = TreatmentExtractor()
            self.component_status['treatment'] = True
            logger.info("Treatment extractor initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize treatment extractor: {e}")
            self.component_status['treatment'] = False
        
        # Initialize sentiment analyzer
        try:
            self.components['sentiment'] = SentimentAnalyzer()
            self.component_status['sentiment'] = True
            logger.info("Sentiment analyzer initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize sentiment analyzer: {e}")
            self.component_status['sentiment'] = False
        
        # Initialize side effect extractor
        try:
            self.components['side_effect'] = SideEffectExtractor()
            self.component_status['side_effect'] = True
            logger.info("Side effect extractor initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize side effect extractor: {e}")
            self.component_status['side_effect'] = False
        
        # Initialize timeline extractor
        try:
            self.components['timeline'] = TimelineExtractor()
            self.component_status['timeline'] = True
            logger.info("Timeline extractor initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize timeline extractor: {e}")
            self.component_status['timeline'] = False
    
    def process_post(self, post_id: str, text: str) -> NLPResult:
        """
        Process a single Reddit post through all NLP components.
        
        Args:
            post_id: Unique identifier for the post
            text: Post content to analyze
            
        Returns:
            NLPResult with all extraction results
        """
        start_time = time.time()
        logger.debug(f"Processing post {post_id} through NLP pipeline")
        
        if not text or not text.strip():
            return NLPResult(
                post_id=post_id,
                treatments=[],
                sentiments=[],
                side_effects=[],
                timelines=[],
                processing_time_seconds=time.time() - start_time,
                success=False,
                error_message="Empty or invalid text content"
            )
        
        # Process through all components with error handling
        results = {}
        component_errors = {}
        
        # Step 1: Extract treatments (required for sentiment analysis)
        treatments = []
        if self.component_status.get('treatment', False):
            try:
                treatments = self.components['treatment'].extract_treatments(text)
                results['treatments'] = treatments
                logger.debug(f"Extracted {len(treatments)} treatments from post {post_id}")
            except Exception as e:
                logger.error(f"Treatment extraction failed for post {post_id}: {e}")
                component_errors['treatment'] = str(e)
                results['treatments'] = []
        else:
            results['treatments'] = []
            component_errors['treatment'] = "Component not initialized"
        
        # Step 2: Analyze sentiment for each treatment
        sentiments = []
        if self.component_status.get('sentiment', False) and treatments:
            try:
                for treatment in treatments:
                    treatment_sentiments = self.components['sentiment'].analyze_treatment_sentiment(
                        text, treatment.treatment_name
                    )
                    sentiments.extend(treatment_sentiments)
                results['sentiments'] = sentiments
                logger.debug(f"Analyzed sentiment for {len(sentiments)} treatment mentions in post {post_id}")
            except Exception as e:
                logger.error(f"Sentiment analysis failed for post {post_id}: {e}")
                component_errors['sentiment'] = str(e)
                results['sentiments'] = []
        else:
            results['sentiments'] = []
            if not self.component_status.get('sentiment', False):
                component_errors['sentiment'] = "Component not initialized"
            elif not treatments:
                logger.debug(f"No treatments found for sentiment analysis in post {post_id}")
        
        # Step 3: Extract side effects and associate with treatments
        side_effects = []
        if self.component_status.get('side_effect', False):
            try:
                raw_side_effects = self.components['side_effect'].extract_side_effects(text)
                # Associate side effects with treatments
                side_effects = self.components['side_effect'].associate_with_treatments(
                    raw_side_effects, treatments
                )
                results['side_effects'] = side_effects
                logger.debug(f"Extracted {len(side_effects)} side effects from post {post_id}")
            except Exception as e:
                logger.error(f"Side effect extraction failed for post {post_id}: {e}")
                component_errors['side_effect'] = str(e)
                results['side_effects'] = []
        else:
            results['side_effects'] = []
            component_errors['side_effect'] = "Component not initialized"
        
        # Step 4: Extract timelines and associate with treatments
        timelines = []
        if self.component_status.get('timeline', False):
            try:
                raw_timelines = self.components['timeline'].extract_timelines(text)
                # Associate timelines with treatments
                treatment_names = [t.treatment_name for t in treatments]
                timelines = self.components['timeline'].associate_with_treatments(
                    raw_timelines, treatment_names
                )
                results['timelines'] = timelines
                logger.debug(f"Extracted {len(timelines)} timelines from post {post_id}")
            except Exception as e:
                logger.error(f"Timeline extraction failed for post {post_id}: {e}")
                component_errors['timeline'] = str(e)
                results['timelines'] = []
        else:
            results['timelines'] = []
            component_errors['timeline'] = "Component not initialized"
        
        # Determine overall success status
        processing_time = time.time() - start_time
        has_any_results = any(len(results[key]) > 0 for key in results)
        has_errors = len(component_errors) > 0
        
        success = has_any_results and not has_errors
        partial_results = has_any_results and has_errors
        
        error_message = None
        if component_errors:
            error_message = f"Component failures: {component_errors}"
        
        return NLPResult(
            post_id=post_id,
            treatments=results.get('treatments', []),
            sentiments=results.get('sentiments', []),
            side_effects=results.get('side_effects', []),
            timelines=results.get('timelines', []),
            processing_time_seconds=processing_time,
            success=success,
            error_message=error_message,
            partial_results=partial_results
        )
    
    def process_posts(self, posts: List[Tuple[str, str]], 
                     progress_callback: Optional[callable] = None) -> Tuple[List[NLPResult], ProcessingMetrics]:
        """
        Process multiple Reddit posts with parallel processing and comprehensive error handling.
        
        Args:
            posts: List of (post_id, text) tuples
            progress_callback: Optional callback function for progress updates
            
        Returns:
            Tuple of (results list, processing metrics)
        """
        if not posts:
            return [], ProcessingMetrics(
                total_posts=0, successful_posts=0, failed_posts=0,
                partial_results_posts=0, total_processing_time=0.0,
                average_time_per_post=0.0, component_failures={}
            )
        
        start_time = time.time()
        logger.info(f"Processing {len(posts)} posts with {self.max_workers} workers")
        
        results = []
        component_failures = {'treatment': 0, 'sentiment': 0, 'side_effect': 0, 'timeline': 0}
        
        # Process posts in parallel using ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all posts for processing
            future_to_post = {
                executor.submit(self.process_post, post_id, text): (post_id, text)
                for post_id, text in posts
            }
            
            completed = 0
            for future in as_completed(future_to_post):
                post_id, text = future_to_post[future]
                
                try:
                    result = future.result()
                    results.append(result)
                    
                    # Track component failures
                    if result.error_message and "Component failures:" in result.error_message:
                        for component in component_failures.keys():
                            if component in result.error_message:
                                component_failures[component] += 1
                    
                except Exception as e:
                    logger.error(f"Unexpected error processing post {post_id}: {e}")
                    logger.error(f"Traceback: {traceback.format_exc()}")
                    
                    # Create failed result
                    failed_result = NLPResult(
                        post_id=post_id,
                        treatments=[],
                        sentiments=[],
                        side_effects=[],
                        timelines=[],
                        processing_time_seconds=0.0,
                        success=False,
                        error_message=f"Unexpected processing error: {str(e)}"
                    )
                    results.append(failed_result)
                
                completed += 1
                
                # Call progress callback if provided
                if progress_callback:
                    try:
                        progress_callback(completed, len(posts))
                    except Exception as e:
                        logger.warning(f"Progress callback failed: {e}")
        
        # Calculate metrics
        total_time = time.time() - start_time
        successful_posts = sum(1 for r in results if r.success)
        failed_posts = sum(1 for r in results if not r.success and not r.partial_results)
        partial_results_posts = sum(1 for r in results if r.partial_results)
        
        metrics = ProcessingMetrics(
            total_posts=len(posts),
            successful_posts=successful_posts,
            failed_posts=failed_posts,
            partial_results_posts=partial_results_posts,
            total_processing_time=total_time,
            average_time_per_post=total_time / len(posts) if posts else 0.0,
            component_failures=component_failures
        )
        
        logger.info(f"Completed processing {len(posts)} posts in {total_time:.2f}s")
        logger.info(f"Success: {successful_posts}, Failed: {failed_posts}, Partial: {partial_results_posts}")
        
        return results, metrics
    
    def get_component_status(self) -> Dict[str, bool]:
        """
        Get status of all NLP components.
        
        Returns:
            Dictionary mapping component names to their initialization status
        """
        return self.component_status.copy()
    
    def validate_components(self) -> Dict[str, Any]:
        """
        Validate all components and return detailed status information.
        
        Returns:
            Dictionary with component validation results
        """
        validation_results = {}
        
        for component_name, component in self.components.items():
            try:
                # Test component with sample text
                test_text = "I took metformin for 3 months and experienced nausea. It helped with my symptoms."
                
                if component_name == 'treatment':
                    result = component.extract_treatments(test_text)
                    validation_results[component_name] = {
                        'status': 'healthy',
                        'test_result_count': len(result),
                        'error': None
                    }
                elif component_name == 'sentiment':
                    result = component.analyze_treatment_sentiment(test_text, "metformin")
                    validation_results[component_name] = {
                        'status': 'healthy',
                        'test_result_count': len(result),
                        'error': None
                    }
                elif component_name == 'side_effect':
                    result = component.extract_side_effects(test_text)
                    validation_results[component_name] = {
                        'status': 'healthy',
                        'test_result_count': len(result),
                        'error': None
                    }
                elif component_name == 'timeline':
                    result = component.extract_timelines(test_text)
                    validation_results[component_name] = {
                        'status': 'healthy',
                        'test_result_count': len(result),
                        'error': None
                    }
                    
            except Exception as e:
                validation_results[component_name] = {
                    'status': 'error',
                    'test_result_count': 0,
                    'error': str(e)
                }
        
        return validation_results