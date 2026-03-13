"""
Sentiment analysis for treatment mentions using vaderSentiment.
"""

from typing import List, Optional
import re
import logging
import sys
import os
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# Handle imports for both direct execution and module import
try:
    from ..data.models import SentimentScore
except ImportError:
    # Add src to path for direct execution
    current_dir = os.path.dirname(os.path.abspath(__file__))
    src_dir = os.path.dirname(current_dir)
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
    from data.models import SentimentScore

logger = logging.getLogger(__name__)


class SentimentAnalyzer:
    """
    Analyzes sentiment for treatment mentions using vaderSentiment.
    
    Provides context-aware sentiment analysis within treatment mention windows.
    """
    
    def __init__(self, sentiment_threshold: float = 0.1, context_window_size: int = 100):
        """
        Initialize sentiment analyzer.
        
        Args:
            sentiment_threshold: Threshold for neutral sentiment classification
            context_window_size: Number of characters around treatment mention for context
        """
        self.sentiment_threshold = sentiment_threshold
        self.context_window_size = context_window_size
        self._analyzer = SentimentIntensityAnalyzer()
        logger.info(f"SentimentAnalyzer initialized with threshold={sentiment_threshold}, window_size={context_window_size}")
    
    def analyze_treatment_sentiment(self, text: str, treatment: str) -> List[SentimentScore]:
        """
        Analyze sentiment for all mentions of a specific treatment in text.
        
        Args:
            text: Text containing treatment mention(s)
            treatment: Treatment name to analyze sentiment for
            
        Returns:
            List of SentimentScore objects for each treatment mention
        """
        if not text or not treatment:
            logger.warning(f"Empty text or treatment provided: text={bool(text)}, treatment={bool(treatment)}")
            return []
        
        # Find all treatment mentions in the text
        treatment_positions = self._find_treatment_positions(text, treatment)
        
        if not treatment_positions:
            logger.debug(f"No mentions of treatment '{treatment}' found in text")
            return []
        
        sentiment_scores = []
        for position in treatment_positions:
            # Extract context window around this mention
            context = self.get_context_window(text, position, self.context_window_size)
            
            # Analyze sentiment of the context
            sentiment_result = self._analyze_context_sentiment(context, treatment)
            sentiment_scores.append(sentiment_result)
        
        logger.info(f"Analyzed {len(sentiment_scores)} sentiment scores for treatment '{treatment}'")
        return sentiment_scores
    
    def _find_treatment_positions(self, text: str, treatment: str) -> List[int]:
        """
        Find all positions where treatment is mentioned in text.
        
        Args:
            text: Text to search in
            treatment: Treatment name to find
            
        Returns:
            List of character positions where treatment is mentioned
        """
        positions = []
        # Use case-insensitive search with word boundaries
        pattern = r'\b' + re.escape(treatment.lower()) + r'\b'
        
        for match in re.finditer(pattern, text.lower()):
            positions.append(match.start())
        
        return positions
    
    def get_context_window(self, text: str, position: int, window_size: int = None) -> str:
        """
        Extract context window around treatment mention position.
        
        Args:
            text: Full text
            position: Character position of treatment mention
            window_size: Number of characters around mention (uses instance default if None)
            
        Returns:
            Context window text
        """
        if window_size is None:
            window_size = self.context_window_size
        
        start = max(0, position - window_size // 2)
        end = min(len(text), position + window_size // 2)
        
        context = text[start:end].strip()
        
        # Try to break at sentence boundaries for cleaner context
        context = self._clean_context_boundaries(context)
        
        return context
    
    def _clean_context_boundaries(self, context: str) -> str:
        """
        Clean context boundaries to avoid cutting words/sentences mid-way.
        
        Args:
            context: Raw context window
            
        Returns:
            Cleaned context with proper boundaries
        """
        # Find sentence boundaries
        sentences = re.split(r'[.!?]+', context)
        
        if len(sentences) <= 1:
            return context
        
        # If we have multiple sentences, try to keep complete sentences
        # Remove first and last if they seem incomplete (no capital letter start)
        if len(sentences) > 2:
            if sentences[0] and not sentences[0].strip()[0].isupper():
                sentences = sentences[1:]
            if sentences[-1] and len(sentences[-1].strip()) < 10:  # Very short ending
                sentences = sentences[:-1]
        
        return '. '.join(s.strip() for s in sentences if s.strip())
    
    def _analyze_context_sentiment(self, context: str, treatment: str) -> SentimentScore:
        """
        Analyze sentiment of context using vaderSentiment.
        
        Args:
            context: Context text to analyze
            treatment: Treatment name for the result
            
        Returns:
            SentimentScore with analysis results
        """
        # Get VADER sentiment scores
        scores = self._analyzer.polarity_scores(context)
        
        # VADER returns compound score between -1 and 1
        compound_score = scores['compound']
        
        # Classify sentiment based on threshold
        if compound_score > self.sentiment_threshold:
            classification = "positive"
        elif compound_score < -self.sentiment_threshold:
            classification = "negative"
        else:
            classification = "neutral"
        
        # Calculate confidence based on the absolute value of compound score
        # and the individual positive/negative/neutral scores
        confidence = self._calculate_confidence(scores)
        
        logger.debug(f"Sentiment analysis for '{treatment}': score={compound_score:.3f}, "
                    f"classification={classification}, confidence={confidence:.3f}")
        
        return SentimentScore(
            treatment=treatment,
            score=compound_score,
            classification=classification,
            confidence=confidence
        )
    
    def _calculate_confidence(self, vader_scores: dict) -> float:
        """
        Calculate confidence score based on VADER component scores.
        
        Args:
            vader_scores: Dictionary with pos, neu, neg, compound scores
            
        Returns:
            Confidence score between 0 and 1
        """
        # Confidence is higher when there's a clear sentiment direction
        # and lower when sentiment is mixed or neutral
        
        pos = vader_scores['pos']
        neg = vader_scores['neg']
        neu = vader_scores['neu']
        compound = abs(vader_scores['compound'])
        
        # If compound score is high, we're more confident
        compound_confidence = compound
        
        # If one sentiment dominates, we're more confident
        max_component = max(pos, neg, neu)
        dominance_confidence = max_component
        
        # Combine both factors
        confidence = (compound_confidence + dominance_confidence) / 2
        
        # Ensure confidence is between 0 and 1
        return min(1.0, max(0.0, confidence))
    
    def analyze_multiple_treatments(self, text: str, treatments: List[str]) -> List[SentimentScore]:
        """
        Analyze sentiment for multiple treatments in the same text.
        
        Args:
            text: Text containing treatment mentions
            treatments: List of treatment names to analyze
            
        Returns:
            List of all SentimentScore objects for all treatments
        """
        all_scores = []
        
        for treatment in treatments:
            scores = self.analyze_treatment_sentiment(text, treatment)
            all_scores.extend(scores)
        
        logger.info(f"Analyzed sentiment for {len(treatments)} treatments, "
                   f"found {len(all_scores)} total sentiment scores")
        
        return all_scores