"""
Caching logic and utilities.
"""

import logging
from typing import Optional, List
from datetime import datetime, timedelta

from .database import DatabaseManager
from .models import RedditPost, TreatmentInsights

logger = logging.getLogger(__name__)


class CacheManager:
    """
    Manages caching logic for Reddit posts and analysis results.
    """
    
    def __init__(self, db_manager: DatabaseManager, cache_enabled: bool = True):
        """
        Initialize cache manager.
        
        Args:
            db_manager: Database manager instance
            cache_enabled: Whether caching is enabled
        """
        self.db_manager = db_manager
        self.cache_enabled = cache_enabled
    
    def should_refresh_posts(self, condition: str, max_age_hours: int = 24) -> bool:
        """
        Determine if Reddit posts should be refreshed for a condition.
        
        Args:
            condition: Medical condition to check
            max_age_hours: Maximum age before refresh needed
            
        Returns:
            True if posts should be refreshed, False otherwise
        """
        if not self.cache_enabled:
            return True
        
        cached_posts = self.db_manager.get_cached_posts(condition, max_age_hours)
        return len(cached_posts) == 0
    
    def should_refresh_analysis(self, condition: str, max_age_hours: int = 24) -> bool:
        """
        Determine if analysis results should be refreshed for a condition.
        
        Args:
            condition: Medical condition to check
            max_age_hours: Maximum age before refresh needed
            
        Returns:
            True if analysis should be refreshed, False otherwise
        """
        if not self.cache_enabled:
            return True
        
        cached_analysis = self.db_manager.get_cached_analysis(condition, max_age_hours)
        return cached_analysis is None
    
    def get_or_fetch_posts(self, condition: str, fetch_func, max_age_hours: int = 24) -> List[RedditPost]:
        """
        Get posts from cache or fetch new ones if needed.
        
        Args:
            condition: Medical condition to get posts for
            fetch_func: Function to call to fetch new posts
            max_age_hours: Maximum age of cached posts
            
        Returns:
            List of RedditPost objects
        """
        if self.should_refresh_posts(condition, max_age_hours):
            logger.info(f"Fetching fresh posts for condition: {condition}")
            posts = fetch_func(condition)
            if self.cache_enabled:
                self.db_manager.cache_reddit_posts(posts, condition)
            return posts
        else:
            logger.info(f"Using cached posts for condition: {condition}")
            return self.db_manager.get_cached_posts(condition, max_age_hours)
    
    def get_or_analyze(self, condition: str, analyze_func, max_age_hours: int = 24) -> TreatmentInsights:
        """
        Get analysis from cache or perform new analysis if needed.
        
        Args:
            condition: Medical condition to analyze
            analyze_func: Function to call to perform analysis
            max_age_hours: Maximum age of cached analysis
            
        Returns:
            TreatmentInsights object
        """
        if self.should_refresh_analysis(condition, max_age_hours):
            logger.info(f"Performing fresh analysis for condition: {condition}")
            insights = analyze_func(condition)
            if self.cache_enabled:
                self.db_manager.cache_analysis_results(insights)
            return insights
        else:
            logger.info(f"Using cached analysis for condition: {condition}")
            return self.db_manager.get_cached_analysis(condition, max_age_hours)