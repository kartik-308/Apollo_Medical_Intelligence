"""
Reddit scraper using public JSON API — no credentials required.
Works by hitting Reddit's public .json endpoints directly.
"""

import json
import os
import time
import requests
import pandas as pd
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, asdict
from datetime import datetime
import logging
from .rate_limiter import RateLimiter

logger = logging.getLogger(__name__)

HEADERS = {"User-Agent": "apollo-prototype:v1.0 (hackathon research tool)"}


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
    Reddit scraper using public JSON API — no API key needed.
    Hits reddit.com/r/<subreddit>/hot.json and search.json endpoints.
    """

    def __init__(self, client_id: str = "", client_secret: str = "", user_agent: str = ""):
        # Credentials kept for interface compatibility but not used
        self.rate_limiter = RateLimiter()
        self.subreddit_mappings = self._load_subreddit_mappings()

    def _load_subreddit_mappings(self) -> Dict[str, List[str]]:
        try:
            resources_path = os.path.join(os.path.dirname(__file__), '..', 'resources', 'subreddits.json')
            with open(resources_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load subreddit mappings: {e}")
            return {}

    def _get_json(self, url: str, params: dict = None) -> Optional[dict]:
        """Make a request to Reddit's public JSON API."""
        try:
            self.rate_limiter.wait_if_needed()
            resp = requests.get(url, headers=HEADERS, params=params, timeout=10)
            if resp.status_code == 200:
                return resp.json()
            elif resp.status_code == 429:
                logger.warning("Rate limited by Reddit, sleeping 10s...")
                time.sleep(10)
                return None
            else:
                logger.warning(f"Reddit returned {resp.status_code} for {url}")
                return None
        except Exception as e:
            logger.error(f"Request failed for {url}: {e}")
            return None

    def fetch_posts(self, condition: str, limit: int = 200) -> List[RedditPost]:
        """Fetch Reddit posts for a medical condition using public JSON API."""
        logger.info(f"Fetching up to {limit} posts for: {condition}")
        subreddits = self.search_subreddits(condition)

        if not subreddits:
            logger.warning(f"No subreddits found for: {condition}")
            return []

        posts = []
        per_sub = max(1, limit // len(subreddits))

        for sub in subreddits:
            try:
                fetched = self._fetch_from_subreddit(sub, condition, per_sub)
                posts.extend(fetched)
                if len(posts) >= limit:
                    break
            except Exception as e:
                logger.error(f"Error fetching r/{sub}: {e}")

        posts = posts[:limit]
        logger.info(f"Fetched {len(posts)} posts for {condition}")
        return posts

    def _fetch_from_subreddit(self, subreddit_name: str, condition: str, limit: int) -> List[RedditPost]:
        """Fetch posts from a subreddit via public JSON endpoints."""
        posts = []
        seen_ids = set()

        # 1. Hot posts
        data = self._get_json(
            f"https://www.reddit.com/r/{subreddit_name}/hot.json",
            params={"limit": min(limit * 2, 100)}
        )
        if data:
            posts += self._parse_listing(data, seen_ids)

        # 2. Search posts if we need more
        if len(posts) < limit:
            data = self._get_json(
                f"https://www.reddit.com/r/{subreddit_name}/search.json",
                params={"q": condition, "restrict_sr": 1, "sort": "relevance", "limit": min(limit * 2, 100)}
            )
            if data:
                posts += self._parse_listing(data, seen_ids)

        # Filter relevant and trim
        posts = [p for p in posts if self._is_relevant(p, condition)]
        logger.info(f"r/{subreddit_name}: {len(posts[:limit])} relevant posts")
        return posts[:limit]

    def _parse_listing(self, data: dict, seen_ids: set) -> List[RedditPost]:
        """Parse Reddit listing JSON into RedditPost objects."""
        posts = []
        try:
            children = data.get("data", {}).get("children", [])
            for child in children:
                d = child.get("data", {})
                post_id = d.get("id", "")
                if not post_id or post_id in seen_ids:
                    continue
                if d.get("selftext") in ["[deleted]", "[removed]", ""]:
                    continue
                seen_ids.add(post_id)
                posts.append(RedditPost(
                    id=post_id,
                    title=d.get("title", ""),
                    content=d.get("selftext", ""),
                    url=f"https://reddit.com{d.get('permalink', '')}",
                    timestamp=datetime.fromtimestamp(d.get("created_utc", 0)),
                    subreddit=d.get("subreddit", ""),
                    author=d.get("author", "[deleted]"),
                    score=d.get("score", 0)
                ))
        except Exception as e:
            logger.error(f"Error parsing listing: {e}")
        return posts

    def _is_relevant(self, post: RedditPost, condition: str) -> bool:
        """Check if post is relevant to the condition."""
        cond = condition.lower()
        return (cond in post.title.lower() or
                cond in post.content.lower() or
                len(post.content) > 50)

    def search_subreddits(self, condition: str) -> List[str]:
        """Find relevant subreddits for a medical condition."""
        condition_lower = condition.lower()
        relevant = []

        for category, subreddits in self.subreddit_mappings.items():
            if condition_lower in category.lower():
                relevant.extend(subreddits)
            else:
                for sub in subreddits:
                    if condition_lower in sub.lower() or sub.lower() in condition_lower:
                        relevant.append(sub)

        relevant.extend(self.subreddit_mappings.get('general_health', []))
        return list(set(relevant))[:5]

    def save_posts_to_json(self, posts: List[RedditPost], condition: str,
                           output_dir: str = "data") -> str:
        """Save posts to JSON file."""
        os.makedirs(output_dir, exist_ok=True)
        posts_data = []
        for post in posts:
            d = asdict(post)
            d['timestamp'] = post.timestamp.isoformat()
            posts_data.append(d)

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
        """Convert posts to pandas DataFrame."""
        if not posts:
            return pd.DataFrame()
        return pd.DataFrame([{
            'id': p.id, 'title': p.title, 'content': p.content,
            'url': p.url, 'timestamp': p.timestamp, 'subreddit': p.subreddit,
            'author': p.author, 'score': p.score, 'content_length': len(p.content)
        } for p in posts])

    def handle_rate_limits(self) -> None:
        self.rate_limiter.wait_if_needed()
