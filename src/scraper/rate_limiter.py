"""
Rate limiting utilities for Reddit API calls.
"""

import time
import logging
from typing import Optional, Callable, Any

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    Rate limiter for Reddit API calls with exponential backoff.
    
    Reddit API allows 60 requests per minute for authenticated users.
    """
    
    def __init__(self, requests_per_minute: int = 60, max_retries: int = 3, base_delay: float = 1.0):
        """
        Initialize rate limiter.
        
        Args:
            requests_per_minute: Maximum requests allowed per minute
            max_retries: Maximum number of retry attempts
            base_delay: Base delay in seconds for exponential backoff
        """
        self.requests_per_minute = requests_per_minute
        self.min_interval = 60.0 / requests_per_minute  # Minimum seconds between requests
        self.last_request_time: Optional[float] = None
        self.consecutive_errors = 0
        self.max_backoff_time = 300  # 5 minutes maximum backoff
        self.max_retries = max_retries
        self.base_delay = base_delay
    
    def wait_if_needed(self) -> None:
        """Wait if necessary to respect rate limits."""
        current_time = time.time()
        
        if self.last_request_time is not None:
            time_since_last = current_time - self.last_request_time
            
            # Calculate required wait time
            required_wait = self.min_interval - time_since_last
            
            # Add exponential backoff for consecutive errors
            if self.consecutive_errors > 0:
                backoff_time = min(
                    2 ** self.consecutive_errors,
                    self.max_backoff_time
                )
                required_wait = max(required_wait, backoff_time)
                logger.warning(f"Rate limit backoff: waiting {backoff_time:.2f} seconds")
            
            if required_wait > 0:
                logger.debug(f"Rate limiting: waiting {required_wait:.2f} seconds")
                time.sleep(required_wait)
        
        self.last_request_time = time.time()
    
    def record_success(self) -> None:
        """Record a successful API call."""
        self.consecutive_errors = 0
    
    def record_error(self) -> None:
        """Record a failed API call for backoff calculation."""
        self.consecutive_errors += 1
        logger.warning(f"API error recorded. Consecutive errors: {self.consecutive_errors}")
    
    def reset(self) -> None:
        """Reset the rate limiter state."""
        self.last_request_time = None
        self.consecutive_errors = 0
        logger.info("Rate limiter reset")
    
    def execute_with_backoff(self, func: Callable, *args, **kwargs) -> Any:
        """
        Execute function with exponential backoff on rate limit errors.
        
        Args:
            func: Function to execute
            *args: Function arguments
            **kwargs: Function keyword arguments
            
        Returns:
            Function result
            
        Raises:
            Exception: If all retry attempts fail
        """
        for attempt in range(self.max_retries + 1):
            try:
                result = func(*args, **kwargs)
                self.record_success()
                return result
            except Exception as e:
                self.record_error()
                
                if attempt == self.max_retries:
                    logger.error(f"All retry attempts failed: {e}")
                    raise
                
                delay = self.base_delay * (2 ** attempt)
                logger.warning(f"Rate limit hit, retrying in {delay}s (attempt {attempt + 1})")
                time.sleep(delay)