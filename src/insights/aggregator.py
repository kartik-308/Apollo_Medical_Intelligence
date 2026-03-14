"""
Insight aggregation engine for combining NLP results into treatment insights.
"""

from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime
import logging
from .statistics import StatisticsCalculator

logger = logging.getLogger(__name__)

# Import data models - handle both relative and absolute imports
try:
    from ..data.models import TreatmentInsight, TreatmentInsights
except ImportError:
    from data.models import TreatmentInsight, TreatmentInsights


class InsightEngine:
    """
    Aggregates NLP results into structured treatment insights.
    
    Combines results from multiple posts to generate statistical summaries
    and treatment comparisons.
    """
    
    def __init__(self):
        """Initialize insight aggregation engine."""
        pass
    
    def aggregate_treatment_insights(self, nlp_results: List, condition: str) -> TreatmentInsights:
        """
        Aggregate NLP results into treatment insights.
        
        Args:
            nlp_results: List of NLPResult objects from processed posts
            condition: Medical condition being analyzed
            
        Returns:
            TreatmentInsights with aggregated data
        """
        start_time = datetime.now()
        logger.info(f"Aggregating insights for {len(nlp_results)} posts")
        
        # Filter successful results
        successful_results = [r for r in nlp_results if r.success]
        logger.info(f"Processing {len(successful_results)} successful results")
        
        # Aggregate treatments by normalized name
        treatment_data = self._aggregate_treatments(successful_results)
        
        # Calculate overall side effects
        overall_side_effects = self._calculate_overall_side_effects(successful_results)
        
        # Create treatment insights
        treatments = []
        for treatment_name, data in treatment_data.items():
            insight = self._create_treatment_insight(treatment_name, data)
            treatments.append(insight)
        
        # Sort treatments by mention count (descending)
        treatments.sort(key=lambda t: t.mention_count, reverse=True)
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        return TreatmentInsights(
            condition=condition,
            analysis_timestamp=datetime.now(),
            total_posts_analyzed=len(nlp_results),
            treatments=treatments,
            overall_side_effects=overall_side_effects,
            processing_time_seconds=processing_time
        )
    
    def calculate_sentiment_statistics(self, sentiments: List) -> Dict[str, float]:
        """
        Calculate sentiment statistics from sentiment scores.
        
        Args:
            sentiments: List of SentimentScore objects
            
        Returns:
            Dictionary with sentiment statistics
        """
        if not sentiments:
            return {
                "positive_percentage": 0.0,
                "negative_percentage": 0.0,
                "neutral_percentage": 0.0,
                "average_score": 0.0
            }
        
        # Count sentiment classifications
        positive_count = sum(1 for s in sentiments if s.classification == 'positive')
        negative_count = sum(1 for s in sentiments if s.classification == 'negative')
        neutral_count = sum(1 for s in sentiments if s.classification == 'neutral')
        
        total = len(sentiments)
        
        # Calculate percentages
        positive_pct = (positive_count / total) * 100
        negative_pct = (negative_count / total) * 100
        neutral_pct = (neutral_count / total) * 100
        
        # Calculate average score
        avg_score = sum(s.score for s in sentiments) / total
        
        return {
            "positive_percentage": round(positive_pct, 1),
            "negative_percentage": round(negative_pct, 1),
            "neutral_percentage": round(neutral_pct, 1),
            "average_score": round(avg_score, 3)
        }
    
    def rank_treatments_by_mentions(self, treatments: List) -> List:
        """
        Rank treatments by mention frequency.
        
        Args:
            treatments: List of TreatmentMention objects
            
        Returns:
            List of treatments ranked by frequency
        """
        # Count mentions by normalized name
        mention_counts = {}
        for treatment in treatments:
            normalized = treatment.normalized_name
            mention_counts[normalized] = mention_counts.get(normalized, 0) + 1
        
        # Sort by count (descending)
        ranked = sorted(mention_counts.items(), key=lambda x: x[1], reverse=True)
        return ranked
    
    def _aggregate_treatments(self, nlp_results: List) -> Dict:
        """
        Aggregate treatment data from NLP results.
        
        Args:
            nlp_results: List of successful NLPResult objects
            
        Returns:
            Dictionary mapping treatment names to aggregated data
        """
        treatment_data = {}
        
        for result in nlp_results:
            # Use pubmed URL format for pubmed posts, reddit for others
            if result.post_id.startswith("pubmed_"):
                pmid = result.post_id.replace("pubmed_", "")
                post_url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
            else:
                post_url = f"https://reddit.com/post/{result.post_id}"
            
            # Process treatments
            for treatment in result.treatments:
                name = treatment.normalized_name
                if name not in treatment_data:
                    treatment_data[name] = {
                        'mentions': [],
                        'sentiments': [],
                        'side_effects': [],
                        'timelines': [],
                        'source_posts': set()
                    }
                
                treatment_data[name]['mentions'].append(treatment)
                treatment_data[name]['source_posts'].add(post_url)
            
            # Process sentiments
            for sentiment in result.sentiments:
                # Find matching treatment by name
                for treatment_name, data in treatment_data.items():
                    if sentiment.treatment.lower() in treatment_name.lower() or treatment_name.lower() in sentiment.treatment.lower():
                        data['sentiments'].append(sentiment)
                        break
            
            # Process side effects
            for side_effect in result.side_effects:
                if side_effect.associated_treatment:
                    # Find matching treatment
                    for treatment_name, data in treatment_data.items():
                        if (side_effect.associated_treatment.lower() in treatment_name.lower() or 
                            treatment_name.lower() in side_effect.associated_treatment.lower()):
                            data['side_effects'].append(side_effect)
                            break
            
            # Process timelines
            for timeline in result.timelines:
                if timeline.associated_treatment:
                    # Find matching treatment
                    for treatment_name, data in treatment_data.items():
                        if (timeline.associated_treatment.lower() in treatment_name.lower() or 
                            treatment_name.lower() in timeline.associated_treatment.lower()):
                            data['timelines'].append(timeline)
                            break
        
        return treatment_data
    
    def _create_treatment_insight(self, treatment_name: str, data: Dict) -> 'TreatmentInsight':
        """
        Create a TreatmentInsight from aggregated data.
        
        Args:
            treatment_name: Normalized treatment name
            data: Aggregated data for the treatment
            
        Returns:
            TreatmentInsight object
        """
        # Calculate sentiment statistics
        sentiment_stats = self.calculate_sentiment_statistics(data['sentiments'])
        
        # Calculate side effect frequencies
        side_effect_counts = {}
        for se in data['side_effects']:
            name = se.normalized_name
            side_effect_counts[name] = side_effect_counts.get(name, 0) + 1
        
        common_side_effects = sorted(side_effect_counts.items(), key=lambda x: x[1], reverse=True)
        
        # Calculate average recovery timeline
        timeline_stats = self.compute_timeline_statistics(data['timelines'])
        
        return TreatmentInsight(
            treatment_name=treatment_name,
            mention_count=len(data['mentions']),
            positive_sentiment_percentage=sentiment_stats['positive_percentage'],
            negative_sentiment_percentage=sentiment_stats['negative_percentage'],
            neutral_sentiment_percentage=sentiment_stats['neutral_percentage'],
            average_sentiment_score=sentiment_stats['average_score'],
            common_side_effects=common_side_effects,
            timeline=timeline_stats,
            source_posts=list(data['source_posts'])
        )
    
    def _calculate_overall_side_effects(self, nlp_results: List) -> List[Tuple[str, int]]:
        """
        Calculate overall side effect frequencies across all treatments.
        
        Args:
            nlp_results: List of successful NLPResult objects
            
        Returns:
            List of (side_effect, frequency) tuples sorted by frequency
        """
        side_effect_counts = {}
        
        for result in nlp_results:
            for side_effect in result.side_effects:
                name = side_effect.normalized_name
                side_effect_counts[name] = side_effect_counts.get(name, 0) + 1
        
        # Sort by frequency (descending)
        return sorted(side_effect_counts.items(), key=lambda x: x[1], reverse=True)
    
    def compute_timeline_statistics(self, timelines: List) -> Dict[str, any]:
        """
        Compute timeline statistics for a treatment.
        Prefers 'recovery' timelines, falls back to 'duration' and 'onset'.
        """
        if not timelines:
            return {'avg_days': None, 'min_days': None, 'max_days': None, 'recovery_mentions': 0}

        # Priority order: recovery > duration > onset > any
        for preferred_type in ('recovery', 'duration', 'onset', None):
            if preferred_type is None:
                subset = timelines
            else:
                subset = [t for t in timelines if t.timeline_type == preferred_type]

            if not subset:
                continue

            days = [t.normalized_days for t in subset if t.normalized_days > 0]
            if not days:
                continue

            avg = StatisticsCalculator.calculate_average_timeline(subset)
            return {
                'avg_days': int(avg),
                'min_days': min(days),
                'max_days': max(days),
                'recovery_mentions': len(subset),
                'timeline_type': preferred_type or 'mixed'
            }

        return {'avg_days': None, 'min_days': None, 'max_days': None, 'recovery_mentions': 0}