"""
Statistical calculations for treatment insights.
"""

from typing import List, Dict, Tuple
import logging

logger = logging.getLogger(__name__)


class StatisticsCalculator:
    """
    Provides statistical calculation utilities for treatment insights.
    """
    
    @staticmethod
    def compute_side_effect_frequencies(side_effects: List) -> Dict[str, int]:
        """
        Compute frequency counts for side effects.
        
        Args:
            side_effects: List of SideEffectMention objects
            
        Returns:
            Dictionary mapping side effect names to frequencies
        """
        frequencies = {}
        for side_effect in side_effects:
            name = side_effect.normalized_name
            frequencies[name] = frequencies.get(name, 0) + 1
        return frequencies
    
    @staticmethod
    def calculate_average_timeline(timelines: List) -> float:
        """
        Calculate average timeline from timeline mentions.
        
        Args:
            timelines: List of TimelineMention objects
            
        Returns:
            Average timeline in days
        """
        if not timelines:
            return 0.0
        
        total_days = sum(timeline.normalized_days for timeline in timelines)
        return total_days / len(timelines)
    
    @staticmethod
    def compute_confidence_intervals(values: List[float], confidence: float = 0.95) -> Tuple[float, float]:
        """
        Compute confidence intervals for a list of values.
        
        Args:
            values: List of numerical values
            confidence: Confidence level (default 0.95)
            
        Returns:
            Tuple of (lower_bound, upper_bound)
        """
        if not values:
            return (0.0, 0.0)
        
        import statistics
        import math
        
        n = len(values)
        if n < 2:
            return (values[0], values[0]) if values else (0.0, 0.0)
        
        mean = statistics.mean(values)
        std_dev = statistics.stdev(values)
        
        # Use t-distribution for small samples, normal for large
        if n < 30:
            # Simplified t-distribution approximation
            t_value = 2.0  # Approximate t-value for 95% confidence
        else:
            t_value = 1.96  # Z-value for 95% confidence
        
        margin_of_error = t_value * (std_dev / math.sqrt(n))
        
        return (mean - margin_of_error, mean + margin_of_error)