"""
Reddit scraper implementation using PRAW API.
"""

try:
    import praw
    PRAW_AVAILABLE = True
except ImportError:
    PRAW_AVAILABLE = False
    praw = None

import json
import os
import time
import pandas as pd
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, asdict
from datetime import datetime
import logging
from .rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


@dataclass
class RedditPost:
    """Data structure for Reddit post information."""
    id: str
    title: str
    content: str
    url: str
    timestamp: datetime
    subreddit: str
    author: str
    score: int


class RedditScraper:
    """
    Reddit scraper for collecting patient discussions using PRAW API.
    
    Handles rate limiting, error recovery, and post filtering for medical conditions.
    """
    
    def __init__(self, client_id: str, client_secret: str, user_agent: str):
        """
        Initialize Reddit scraper with API credentials.
        
        Args:
            client_id: Reddit API client ID
            client_secret: Reddit API client secret
            user_agent: User agent string for API requests
        """
        self.client_id = client_id
        self.client_secret = client_secret
        self.user_agent = user_agent
        self._reddit = None
        self.rate_limiter = RateLimiter()
        
        # Load subreddit mappings
        self.subreddit_mappings = self._load_subreddit_mappings()
    
    def _load_subreddit_mappings(self) -> Dict[str, List[str]]:
        """Load subreddit mappings from resources file."""
        try:
            resources_path = os.path.join(os.path.dirname(__file__), '..', 'resources', 'subreddits.json')
            with open(resources_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load subreddit mappings: {e}")
            return {}
    
    def _initialize_reddit_client(self):
        """Initialize PRAW Reddit client with error handling."""
        if not PRAW_AVAILABLE:
            raise ImportError("PRAW library not available. Install with: pip install praw")
            
        if self._reddit is None:
            try:
                self._reddit = praw.Reddit(
                    client_id=self.client_id,
                    client_secret=self.client_secret,
                    user_agent=self.user_agent
                )
                # Test connection
                self._reddit.user.me()
                logger.info("Reddit client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Reddit client: {e}")
                raise
        return self._reddit
    
    def fetch_posts(self, condition: str, limit: int = 200) -> List[RedditPost]:
        """
        Fetch Reddit posts related to a medical condition.
        
        Args:
            condition: Medical condition to search for
            limit: Maximum number of posts to fetch
            
        Returns:
            List of RedditPost objects containing post data
        """
        logger.info(f"Fetching {limit} posts for condition: {condition}")
        
        try:
            reddit = self._initialize_reddit_client()
            subreddits = self.search_subreddits(condition)
            
            if not subreddits:
                logger.warning(f"No subreddits found for condition: {condition}")
                return []
            
            posts = []
            posts_per_subreddit = max(1, limit // len(subreddits))
            
            for subreddit_name in subreddits:
                try:
                    subreddit_posts = self._fetch_from_subreddit(
                        reddit, subreddit_name, condition, posts_per_subreddit
                    )
                    posts.extend(subreddit_posts)
                    
                    if len(posts) >= limit:
                        break
                        
                except Exception as e:
                    logger.error(f"Error fetching from r/{subreddit_name}: {e}")
                    continue
            
            # Trim to exact limit
            posts = posts[:limit]
            logger.info(f"Successfully fetched {len(posts)} posts for {condition}")
            return posts
            
        except Exception as e:
            logger.error(f"Error in fetch_posts: {e}")
            return []
    
    def _fetch_from_subreddit(self, reddit, subreddit_name: str, 
                            condition: str, limit: int) -> List[RedditPost]:
        """Fetch posts from a specific subreddit."""
        if not PRAW_AVAILABLE:
            logger.warning("PRAW not available, returning empty results")
            return []
            
        posts = []
        
        try:
            subreddit = reddit.subreddit(subreddit_name)
            
            # Search for posts containing the condition
            search_query = condition.lower()
            
            # Get hot posts first, then search results
            for submission in subreddit.hot(limit=limit * 2):  # Get more to filter
                self.rate_limiter.wait_if_needed()
                
                if self._is_relevant_post(submission, condition):
                    post = self._convert_to_reddit_post(submission)
                    if post:
                        posts.append(post)
                        
                    if len(posts) >= limit:
                        break
            
            # If we need more posts, search specifically
            if len(posts) < limit:
                remaining = limit - len(posts)
                for submission in subreddit.search(search_query, limit=remaining * 2):
                    self.rate_limiter.wait_if_needed()
                    
                    if self._is_relevant_post(submission, condition):
                        post = self._convert_to_reddit_post(submission)
                        if post and post.id not in [p.id for p in posts]:
                            posts.append(post)
                            
                        if len(posts) >= limit:
                            break
            
            logger.info(f"Fetched {len(posts)} posts from r/{subreddit_name}")
            
        except Exception as e:
            logger.error(f"Error fetching from r/{subreddit_name}: {e}")
        
        return posts
    
    def _is_relevant_post(self, submission, condition: str) -> bool:
        """Check if a post is relevant to the medical condition."""
        if not submission.selftext and not submission.title:
            return False
            
        # Check if post is deleted or removed
        if submission.selftext in ['[deleted]', '[removed]'] or not submission.author:
            return False
        
        # Check if condition appears in title or content
        condition_lower = condition.lower()
        title_lower = submission.title.lower()
        content_lower = submission.selftext.lower()
        
        return (condition_lower in title_lower or 
                condition_lower in content_lower or
                len(submission.selftext) > 50)  # Include substantial posts
    
    def _convert_to_reddit_post(self, submission) -> Optional[RedditPost]:
        """Convert PRAW submission to RedditPost object."""
        try:
            return RedditPost(
                id=submission.id,
                title=submission.title,
                content=submission.selftext or "",
                url=f"https://reddit.com{submission.permalink}",
                timestamp=datetime.fromtimestamp(submission.created_utc),
                subreddit=submission.subreddit.display_name,
                author=str(submission.author) if submission.author else "[deleted]",
                score=submission.score
            )
        except Exception as e:
            logger.error(f"Error converting submission {submission.id}: {e}")
            return None
    
    def search_subreddits(self, condition: str) -> List[str]:
        """
        Find relevant subreddits for a medical condition.
        
        Args:
            condition: Medical condition to find subreddits for
            
        Returns:
            List of subreddit names
        """
        condition_lower = condition.lower()
        relevant_subreddits = []
        
        # Direct condition match
        if condition_lower in [sub.lower() for category in self.subreddit_mappings.values() 
                              for sub in category]:
            relevant_subreddits.append(condition_lower)
        
        # Category-based matching
        for category, subreddits in self.subreddit_mappings.items():
            if condition_lower in category.lower():
                relevant_subreddits.extend(subreddits)
            else:
                # Check if condition matches any subreddit in category
                for subreddit in subreddits:
                    if condition_lower in subreddit.lower() or subreddit.lower() in condition_lower:
                        relevant_subreddits.append(subreddit)
        
        # Always include general health subreddits
        relevant_subreddits.extend(self.subreddit_mappings.get('general_health', []))
        
        # Remove duplicates and return
        return list(set(relevant_subreddits))[:5]  # Limit to 5 subreddits
    
    def save_posts_to_json(self, posts: List[RedditPost], condition: str, 
                          output_dir: str = "data") -> str:
        """
        Save posts to JSON file.
        
        Args:
            posts: List of RedditPost objects
            condition: Medical condition (used for filename)
            output_dir: Output directory
            
        Returns:
            Path to saved file
        """
        os.makedirs(output_dir, exist_ok=True)
        
        # Convert posts to dictionaries for JSON serialization
        posts_data = []
        for post in posts:
            post_dict = asdict(post)
            post_dict['timestamp'] = post.timestamp.isoformat()
            posts_data.append(post_dict)
        
        filename = f"{condition.lower().replace(' ', '_')}_posts.json"
        filepath = os.path.join(output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump({
                'condition': condition,
                'total_posts': len(posts),
                'scraped_at': datetime.now().isoformat(),
                'posts': posts_data
            }, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved {len(posts)} posts to {filepath}")
        return filepath
    
    def posts_to_dataframe(self, posts: List[RedditPost]) -> pd.DataFrame:
        """Convert posts to pandas DataFrame for analysis."""
        if not posts:
            return pd.DataFrame()
        
        data = []
        for post in posts:
            data.append({
                'id': post.id,
                'title': post.title,
                'content': post.content,
                'url': post.url,
                'timestamp': post.timestamp,
                'subreddit': post.subreddit,
                'author': post.author,
                'score': post.score,
                'content_length': len(post.content)
            })
        
        return pd.DataFrame(data)
    
    def handle_rate_limits(self) -> None:
        """Handle Reddit API rate limiting with exponential backoff."""
        self.rate_limiter.wait_if_needed()