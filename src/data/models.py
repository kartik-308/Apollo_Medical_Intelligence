"""
Data models for Apollo system.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Tuple, Dict, Any


@dataclass
class TreatmentMention:
    """Data structure for treatment mentions in text."""
    treatment_name: str
    normalized_name: str
    context_sentence: str
    position: int
    confidence: float


@dataclass
class SentimentScore:
    """Data structure for sentiment analysis results."""
    treatment: str
    score: float  # -1 to 1
    classification: str  # positive, negative, neutral
    confidence: float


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


@dataclass
class SideEffectMention:
    """Data structure for side effect mentions in text."""
    side_effect: str
    normalized_name: str
    associated_treatment: Optional[str]
    context_sentence: str
    severity_indicator: Optional[str]


@dataclass
class TimelineMention:
    """Data structure for timeline mentions in text."""
    timeline_text: str
    normalized_days: int
    associated_treatment: Optional[str]
    context_sentence: str
    timeline_type: str  # recovery, onset, duration, frequency


@dataclass
class NLPResult:
    """Combined results from all NLP processing components."""
    post_id: str
    treatments: List[TreatmentMention]
    sentiments: List[SentimentScore]
    side_effects: List[SideEffectMention]
    timelines: List[TimelineMention]
    processing_time_seconds: float
    success: bool
    error_message: Optional[str] = None
    partial_results: bool = False


@dataclass
class ProcessingMetrics:
    """Metrics for pipeline processing performance."""
    total_posts: int
    successful_posts: int
    failed_posts: int
    partial_results_posts: int
    total_processing_time: float
    average_time_per_post: float
    component_failures: Dict[str, int]


@dataclass
class TreatmentInsight:
    """Aggregated insights for a specific treatment."""
    treatment_name: str
    mention_count: int
    positive_sentiment_percentage: float
    negative_sentiment_percentage: float
    neutral_sentiment_percentage: float
    average_sentiment_score: float
    common_side_effects: List[Tuple[str, int]]  # (side_effect, frequency)
    timeline: Dict[str, any]  # Timeline statistics (avg_days, min_days, max_days, recovery_mentions)
    source_posts: List[str]  # URLs to original posts


@dataclass
class TreatmentInsights:
    """Complete treatment insights for a medical condition."""
    condition: str
    analysis_timestamp: datetime
    total_posts_analyzed: int
    treatments: List[TreatmentInsight]
    overall_side_effects: List[Tuple[str, int]]
    processing_time_seconds: float