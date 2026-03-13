"""
SQLite database operations for caching and persistence.
"""

import sqlite3
import logging
from typing import List, Optional
from datetime import datetime
import json

from .models import RedditPost, TreatmentInsights

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    Manages SQLite database operations for caching analysis results.
    """
    
    def __init__(self, db_path: str = "apollo.db"):
        """
        Initialize database manager.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database schema."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Reddit posts cache table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reddit_posts (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    content TEXT NOT NULL,
                    url TEXT NOT NULL,
                    timestamp DATETIME NOT NULL,
                    subreddit TEXT NOT NULL,
                    author TEXT NOT NULL,
                    score INTEGER NOT NULL,
                    condition TEXT NOT NULL,
                    cached_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Analysis results cache table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS analysis_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    condition TEXT NOT NULL,
                    insights_json TEXT NOT NULL,
                    analysis_timestamp DATETIME NOT NULL,
                    cached_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            conn.commit()
            logger.info("Database schema initialized")
    
    def cache_reddit_posts(self, posts: List[RedditPost], condition: str):
        """
        Cache Reddit posts for a medical condition.
        
        Args:
            posts: List of RedditPost objects to cache
            condition: Medical condition the posts relate to
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            for post in posts:
                cursor.execute("""
                    INSERT OR REPLACE INTO reddit_posts 
                    (id, title, content, url, timestamp, subreddit, author, score, condition)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    post.id, post.title, post.content, post.url,
                    post.timestamp, post.subreddit, post.author, post.score, condition
                ))
            
            conn.commit()
            logger.info(f"Cached {len(posts)} posts for condition: {condition}")
    
    def get_cached_posts(self, condition: str, max_age_hours: int = 24) -> List[RedditPost]:
        """
        Retrieve cached Reddit posts for a condition.
        
        Args:
            condition: Medical condition to get posts for
            max_age_hours: Maximum age of cached posts in hours
            
        Returns:
            List of cached RedditPost objects
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, title, content, url, timestamp, subreddit, author, score
                FROM reddit_posts 
                WHERE condition = ? 
                AND cached_at > datetime('now', '-{} hours')
                ORDER BY timestamp DESC
            """.format(max_age_hours), (condition,))
            
            posts = []
            for row in cursor.fetchall():
                posts.append(RedditPost(
                    id=row[0], title=row[1], content=row[2], url=row[3],
                    timestamp=datetime.fromisoformat(row[4]),
                    subreddit=row[5], author=row[6], score=row[7]
                ))
            
            logger.info(f"Retrieved {len(posts)} cached posts for condition: {condition}")
            return posts
    
    def cache_analysis_results(self, insights: TreatmentInsights):
        """
        Cache analysis results for a medical condition.
        
        Args:
            insights: TreatmentInsights object to cache
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            insights_json = json.dumps(insights, default=str)
            
            cursor.execute("""
                INSERT INTO analysis_results (condition, insights_json, analysis_timestamp)
                VALUES (?, ?, ?)
            """, (insights.condition, insights_json, insights.analysis_timestamp))
            
            conn.commit()
            logger.info(f"Cached analysis results for condition: {insights.condition}")
    
    def get_cached_analysis(self, condition: str, max_age_hours: int = 24) -> Optional[TreatmentInsights]:
        """
        Retrieve cached analysis results for a condition.
        
        Args:
            condition: Medical condition to get analysis for
            max_age_hours: Maximum age of cached analysis in hours
            
        Returns:
            TreatmentInsights object if found, None otherwise
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT insights_json FROM analysis_results 
                WHERE condition = ? 
                AND cached_at > datetime('now', '-{} hours')
                ORDER BY cached_at DESC LIMIT 1
            """.format(max_age_hours), (condition,))
            
            row = cursor.fetchone()
            if row:
                # TODO: Implement JSON deserialization to TreatmentInsights
                logger.info(f"Retrieved cached analysis for condition: {condition}")
                return None  # Placeholder until deserialization is implemented
            
            return None