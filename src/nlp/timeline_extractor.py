"""
Timeline extraction from patient discussions using regex patterns.
"""

import re
from typing import List, Optional, Dict, Tuple
from dataclasses import dataclass
import logging

from data.models import TimelineMention

logger = logging.getLogger(__name__)


class TimelineExtractor:
    """
    Extracts timeline mentions from patient discussion text.
    
    Uses regex patterns to identify and normalize time expressions.
    """
    
    def __init__(self):
        """Initialize timeline extractor with regex patterns."""
        self._time_patterns = self._build_time_patterns()
        self._number_words = self._build_number_words()
        self._timeline_context_patterns = self._build_context_patterns()
    
    def _build_time_patterns(self) -> List[Tuple[str, str]]:
        """Build regex patterns for time expression detection."""
        patterns = [
            # Compound expressions (check first to avoid partial matches)
            (r'\b(\d+)\s+(week|weeks|month|months|year|years)\s+and\s+(\d+)\s+(day|days)\b', 'compound'),
            
            # Numeric patterns with units
            (r'\b(\d+(?:\.\d+)?)\s*(?:-\s*(\d+(?:\.\d+)?))?\s*(day|days|week|weeks|month|months|year|years)\b', 'numeric'),
            
            # Written number patterns
            (r'\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred)\s+(day|days|week|weeks|month|months|year|years)\b', 'written'),
            
            # Range patterns
            (r'\b(\d+)\s*-\s*(\d+)\s*(day|days|week|weeks|month|months|year|years)\b', 'range'),
            
            # Relative expressions
            (r'\b(?:after|within|in|for|during|over)\s+(?:about\s+|around\s+)?(\d+(?:\.\d+)?)\s*(day|days|week|weeks|month|months|year|years)\b', 'relative'),
            (r'\b(?:after|within|in|for|during|over)\s+(?:about\s+|around\s+)?(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\s+(day|days|week|weeks|month|months|year|years)\b', 'relative_written'),
        ]
        return patterns
    
    def _build_number_words(self) -> Dict[str, int]:
        """Build mapping of written numbers to integers."""
        return {
            'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
            'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
            'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14, 'fifteen': 15,
            'sixteen': 16, 'seventeen': 17, 'eighteen': 18, 'nineteen': 19, 'twenty': 20,
            'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60, 'seventy': 70,
            'eighty': 80, 'ninety': 90, 'hundred': 100
        }
    
    def _build_context_patterns(self) -> Dict[str, List[str]]:
        """Build patterns for timeline type classification."""
        return {
            'recovery': [
                r'\b(?:recovered|better|improved|healed|cured|fixed|relief|resolved|cleared)\b',
                r'\b(?:recovery|improvement|healing|progress|results)\b',
                r'\b(?:started feeling better|began to improve|got better|feeling great)\b',
                r'\b(?:worked|helped|effective|success|noticed difference|saw results)\b',
                r'\b(?:symptoms gone|pain gone|acne cleared|periods regular|cycles normal)\b',
                r'\b(?:after taking|after starting|after using|after trying)\b',
                r'\b(?:within \d|after \d|in \d|took \d)\b',
            ],
            'onset': [
                r'\b(?:started|began|onset|first|initial)\b',
                r'\b(?:symptoms appeared|side effects started|problems began)\b',
                r'\b(?:noticed|experienced|developed)\b'
            ],
            'duration': [
                r'\b(?:took|used|on|taking|using|been on|have been)\b',
                r'\b(?:treatment lasted|therapy for|medication for)\b',
                r'\b(?:continued|maintained|stayed on)\b'
            ],
            'frequency': [
                r'\b(?:every|each|daily|weekly|monthly)\b',
                r'\b(?:times per|doses per|frequency)\b'
            ]
        }
    
    def extract_timelines(self, text: str) -> List[TimelineMention]:
        """
        Extract timeline mentions from text.
        
        Args:
            text: Patient discussion text to analyze
            
        Returns:
            List of TimelineMention objects
        """
        logger.info(f"Extracting timelines from text of length {len(text)}")
        
        timelines = []
        sentences = self._split_into_sentences(text)
        
        for sentence in sentences:
            sentence_timelines = self._extract_from_sentence(sentence)
            timelines.extend(sentence_timelines)
        
        logger.info(f"Found {len(timelines)} timeline mentions")
        return timelines
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences for context extraction."""
        # Simple sentence splitting - could be enhanced with spaCy
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _extract_from_sentence(self, sentence: str) -> List[TimelineMention]:
        """Extract timeline mentions from a single sentence."""
        timelines = []
        found_positions = set()  # Track positions to avoid duplicates
        
        for pattern, pattern_type in self._time_patterns:
            matches = re.finditer(pattern, sentence, re.IGNORECASE)
            
            for match in matches:
                # Check for overlapping matches to avoid duplicates
                start, end = match.span()
                if any(pos in range(start, end + 1) for pos in found_positions):
                    continue
                
                timeline_text = match.group(0)
                normalized_days = self._normalize_match(match, pattern_type)
                timeline_type = self._classify_timeline_type(sentence)
                
                if normalized_days > 0:  # Only include valid timelines
                    timeline = TimelineMention(
                        timeline_text=timeline_text,
                        normalized_days=normalized_days,
                        associated_treatment=None,  # Will be set later
                        context_sentence=sentence,
                        timeline_type=timeline_type
                    )
                    timelines.append(timeline)
                    
                    # Mark positions as used
                    for pos in range(start, end + 1):
                        found_positions.add(pos)
        
        return timelines
    
    def _normalize_match(self, match, pattern_type: str) -> int:
        """Normalize a regex match to days."""
        try:
            if pattern_type == 'numeric':
                return self._normalize_numeric_match(match)
            elif pattern_type == 'written':
                return self._normalize_written_match(match)
            elif pattern_type == 'range':
                return self._normalize_range_match(match)
            elif pattern_type in ['relative', 'relative_written']:
                return self._normalize_relative_match(match, pattern_type)
            elif pattern_type == 'compound':
                return self._normalize_compound_match(match)
            else:
                return 0
        except (ValueError, IndexError) as e:
            logger.warning(f"Failed to normalize timeline match: {match.group(0)}, error: {e}")
            return 0
    
    def _normalize_numeric_match(self, match) -> int:
        """Normalize numeric time expressions."""
        groups = match.groups()
        num1 = float(groups[0])
        num2 = float(groups[1]) if groups[1] else None
        unit = groups[2].lower()
        
        # Handle ranges by taking average
        if num2:
            num = (num1 + num2) / 2
        else:
            num = num1
        
        return self._convert_to_days(num, unit)
    
    def _normalize_written_match(self, match) -> int:
        """Normalize written number time expressions."""
        groups = match.groups()
        number_word = groups[0].lower()
        unit = groups[1].lower()
        
        if number_word in self._number_words:
            num = self._number_words[number_word]
            return self._convert_to_days(num, unit)
        
        return 0
    
    def _normalize_range_match(self, match) -> int:
        """Normalize range time expressions."""
        groups = match.groups()
        num1 = float(groups[0])
        num2 = float(groups[1])
        unit = groups[2].lower()
        
        # Take average of range
        avg = (num1 + num2) / 2
        return self._convert_to_days(avg, unit)
    
    def _normalize_relative_match(self, match, pattern_type: str) -> int:
        """Normalize relative time expressions."""
        groups = match.groups()
        
        if pattern_type == 'relative':
            num = float(groups[0])
            unit = groups[1].lower()
        else:  # relative_written
            number_word = groups[0].lower()
            unit = groups[1].lower()
            if number_word in self._number_words:
                num = self._number_words[number_word]
            else:
                return 0
        
        return self._convert_to_days(num, unit)
    
    def _normalize_compound_match(self, match) -> int:
        """Normalize compound time expressions like '2 weeks and 3 days'."""
        groups = match.groups()
        num1 = float(groups[0])
        unit1 = groups[1].lower()
        num2 = float(groups[2])
        unit2 = groups[3].lower()
        
        days1 = self._convert_to_days(num1, unit1)
        days2 = self._convert_to_days(num2, unit2)
        
        return days1 + days2
    
    def _convert_to_days(self, num: float, unit: str) -> int:
        """Convert time value to days."""
        unit = unit.lower().rstrip('s')  # Remove plural 's'
        
        conversions = {
            'day': 1,
            'week': 7,
            'month': 30,  # Approximate
            'year': 365   # Approximate
        }
        
        if unit in conversions:
            return int(num * conversions[unit])
        
        return 0
    
    def _classify_timeline_type(self, sentence: str) -> str:
        """Classify the type of timeline based on context."""
        sentence_lower = sentence.lower()
        
        # Check each timeline type pattern
        for timeline_type, patterns in self._timeline_context_patterns.items():
            for pattern in patterns:
                if re.search(pattern, sentence_lower):
                    return timeline_type
        
        # Default to duration if no specific context found
        return 'duration'
    
    def normalize_time_units(self, timeline: str) -> int:
        """
        Normalize time expression to days.
        
        Args:
            timeline: Time expression text
            
        Returns:
            Number of days
        """
        # Use the same patterns as extract_timelines for consistency
        for pattern, pattern_type in self._time_patterns:
            match = re.search(pattern, timeline, re.IGNORECASE)
            if match:
                return self._normalize_match(match, pattern_type)
        
        return 0
    
    def associate_with_treatments(self, timelines: List[TimelineMention],
                                treatments: List[str]) -> List[TimelineMention]:
        """
        Associate timelines with nearby treatment mentions.
        
        Args:
            timelines: List of timeline mentions
            treatments: List of treatment mentions (treatment names)
            
        Returns:
            List of timelines with treatment associations
        """
        if not treatments:
            return timelines
        
        # Create a copy to avoid modifying the original list
        updated_timelines = []
        
        for timeline in timelines:
            # Find the best treatment match in the same sentence
            best_treatment = self._find_closest_treatment(timeline.context_sentence, treatments)
            
            # Create updated timeline with treatment association
            updated_timeline = TimelineMention(
                timeline_text=timeline.timeline_text,
                normalized_days=timeline.normalized_days,
                associated_treatment=best_treatment,
                context_sentence=timeline.context_sentence,
                timeline_type=timeline.timeline_type
            )
            updated_timelines.append(updated_timeline)
        
        return updated_timelines
    
    def _find_closest_treatment(self, sentence: str, treatments: List[str]) -> Optional[str]:
        """Find the treatment mentioned in the sentence."""
        sentence_lower = sentence.lower()
        
        # Look for exact matches first
        for treatment in treatments:
            if treatment.lower() in sentence_lower:
                return treatment
        
        # Look for partial matches (for normalized treatment names)
        for treatment in treatments:
            treatment_words = treatment.lower().split()
            # Check if any significant word from treatment name appears
            for word in treatment_words:
                if len(word) > 3 and word in sentence_lower:
                    return treatment
        
        return None