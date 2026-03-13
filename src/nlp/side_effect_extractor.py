"""
Side effect extraction from patient discussions using keyword matching and regex.
"""

from typing import List, Optional, Dict, Set, Tuple
import json
import re
import os
import logging
import sys

# Add the src directory to the path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from data.models import SideEffectMention, TreatmentMention

logger = logging.getLogger(__name__)


class SideEffectExtractor:
    """
    Extracts side effect mentions from patient discussion text.
    
    Uses keyword matching and regex patterns for side effect identification.
    Associates side effects with nearby treatment mentions when possible.
    """
    
    def __init__(self):
        """Initialize side effect extractor."""
        self._side_effect_keywords = {}
        self._keyword_to_normalized = {}
        self._severity_patterns = {}
        self._side_effect_patterns = []
        self._load_side_effect_keywords()
        self._initialize_patterns()
    
    def _load_side_effect_keywords(self):
        """Load side effect keyword lists from resources."""
        try:
            # Get the path to resources directory relative to this file
            current_dir = os.path.dirname(os.path.abspath(__file__))
            # Go up to src, then to resources
            resources_path = os.path.join(current_dir, "..", "resources", "side_effects.json")
            resources_path = os.path.normpath(resources_path)
            
            # If that doesn't work, try alternative paths
            if not os.path.exists(resources_path):
                # Try from project root - go up two levels from nlp to apollo-prototype, then to src/resources
                project_root = os.path.dirname(os.path.dirname(current_dir))
                resources_path = os.path.join(project_root, "src", "resources", "side_effects.json")
                resources_path = os.path.normpath(resources_path)
                
                if not os.path.exists(resources_path):
                    # Try direct path from current working directory
                    resources_path = os.path.join(os.getcwd(), "src", "resources", "side_effects.json")
                    resources_path = os.path.normpath(resources_path)
            
            with open(resources_path, 'r', encoding='utf-8') as f:
                self._side_effect_keywords = json.load(f)
            
            # Create reverse mapping from keywords to normalized names
            self._keyword_to_normalized = {}
            for category, keywords in self._side_effect_keywords.items():
                for keyword in keywords:
                    self._keyword_to_normalized[keyword.lower()] = keyword.lower()
            
            logger.info(f"Loaded {len(self._side_effect_keywords)} side effect categories from {resources_path}")
            
        except (FileNotFoundError, json.JSONDecodeError) as e:
            logger.error(f"Could not load side effect keywords: {e}")
            # Fallback to basic keywords for testing
            self._side_effect_keywords = {
                "gastrointestinal": ["nausea", "vomiting", "diarrhea", "stomach pain", "abdominal pain", "bloating", "gas"],
                "neurological": ["headache", "headaches", "dizziness", "fatigue", "tiredness", "brain fog", "insomnia"],
                "skin": ["rash", "itching", "acne", "breakouts"],
                "hormonal": ["mood swings", "weight gain", "weight loss", "hair loss"]
            }
            self._keyword_to_normalized = {}
            for category, keywords in self._side_effect_keywords.items():
                for keyword in keywords:
                    self._keyword_to_normalized[keyword.lower()] = keyword.lower()
            logger.info("Using fallback side effect keywords")
    
    def _initialize_patterns(self):
        """Initialize regex patterns for side effect detection."""
        # Severity indicators
        self._severity_patterns = {
            'mild': r'\b(mild|slight|minor|little|small)\b',
            'moderate': r'\b(moderate|medium|some|noticeable)\b',
            'severe': r'\b(severe|serious|major|extreme|terrible|awful|horrible|intense|bad|worse|worst)\b'
        }
        
        # Common side effect expression patterns
        self._side_effect_patterns = [
            r'\b(?:caused|experiencing|experienced|having|had|got|getting|developed|suffer|suffering|felt)\s+([^.!?]*?(?:' + '|'.join(self._keyword_to_normalized.keys()) + r')[^.!?]*?)\b',
            r'\b([^.!?]*?(?:' + '|'.join(self._keyword_to_normalized.keys()) + r')[^.!?]*?)\s+(?:from|due to|because of|after|since)\b',
            r'\bside effects?\s+(?:include|are|were|like|such as)?\s*:?\s*([^.!?]*?(?:' + '|'.join(self._keyword_to_normalized.keys()) + r')[^.!?]*?)\b',
            r'\b(?:gave me|made me|left me with)\s+([^.!?]*?(?:' + '|'.join(self._keyword_to_normalized.keys()) + r')[^.!?]*?)\b'
        ]
    
    def extract_side_effects(self, text: str) -> List[SideEffectMention]:
        """
        Extract side effect mentions from text.
        
        Args:
            text: Patient discussion text to analyze
            
        Returns:
            List of SideEffectMention objects
        """
        if not text or not text.strip():
            return []
        
        logger.debug(f"Extracting side effects from text of length {len(text)}")
        
        mentions = []
        
        # Extract using keyword matching
        keyword_mentions = self._extract_by_keywords(text)
        mentions.extend(keyword_mentions)
        
        # Extract using regex patterns
        pattern_mentions = self._extract_by_patterns(text)
        mentions.extend(pattern_mentions)
        
        # Remove duplicates and merge overlapping mentions
        mentions = self._deduplicate_mentions(mentions)
        
        logger.debug(f"Found {len(mentions)} side effect mentions")
        return mentions
    
    def _extract_by_keywords(self, text: str) -> List[SideEffectMention]:
        """Extract side effects using keyword matching."""
        mentions = []
        text_lower = text.lower()
        
        for keyword in self._keyword_to_normalized.keys():
            # Use word boundaries to avoid partial matches
            pattern = r'\b' + re.escape(keyword) + r'\b'
            
            for match in re.finditer(pattern, text_lower):
                start_pos = match.start()
                end_pos = match.end()
                
                # Extract context sentence
                context = self._extract_context_sentence(text, start_pos, end_pos)
                
                # Detect severity indicator
                severity = self._detect_severity(context)
                
                mention = SideEffectMention(
                    side_effect=text[start_pos:end_pos],
                    normalized_name=self._normalize_side_effect(keyword),
                    associated_treatment=None,  # Will be set later
                    context_sentence=context,
                    severity_indicator=severity
                )
                mentions.append(mention)
        
        return mentions
    
    def _extract_by_patterns(self, text: str) -> List[SideEffectMention]:
        """Extract side effects using regex patterns."""
        mentions = []
        
        for pattern in self._side_effect_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                matched_text = match.group(1) if match.groups() else match.group(0)
                
                # Check if the matched text contains any known side effects
                side_effects_in_match = self._find_side_effects_in_text(matched_text)
                
                for side_effect, start_offset in side_effects_in_match:
                    # Calculate absolute position
                    abs_start = match.start(1) + start_offset if match.groups() else match.start() + start_offset
                    abs_end = abs_start + len(side_effect)
                    
                    # Extract context sentence
                    context = self._extract_context_sentence(text, abs_start, abs_end)
                    
                    # Detect severity indicator
                    severity = self._detect_severity(context)
                    
                    mention = SideEffectMention(
                        side_effect=side_effect,
                        normalized_name=self._normalize_side_effect(side_effect),
                        associated_treatment=None,  # Will be set later
                        context_sentence=context,
                        severity_indicator=severity
                    )
                    mentions.append(mention)
        
        return mentions
    
    def _find_side_effects_in_text(self, text: str) -> List[Tuple[str, int]]:
        """Find all side effects mentioned in a text snippet."""
        side_effects = []
        text_lower = text.lower()
        
        for keyword in self._keyword_to_normalized.keys():
            pattern = r'\b' + re.escape(keyword) + r'\b'
            for match in re.finditer(pattern, text_lower):
                side_effects.append((text[match.start():match.end()], match.start()))
        
        return side_effects
    
    def _extract_context_sentence(self, text: str, start_pos: int, end_pos: int, 
                                 context_chars: int = 100) -> str:
        """
        Extract context sentence around side effect mention.
        
        Args:
            text: Full text
            start_pos: Start position of side effect mention
            end_pos: End position of side effect mention
            context_chars: Number of characters to include on each side
            
        Returns:
            Context sentence containing the side effect mention
        """
        # Calculate context boundaries
        context_start = max(0, start_pos - context_chars)
        context_end = min(len(text), end_pos + context_chars)
        
        # Extract context
        context = text[context_start:context_end].strip()
        
        # Try to find sentence boundaries
        sentences = re.split(r'[.!?]+', context)
        
        # Find the sentence containing the side effect
        side_effect_text = text[start_pos:end_pos]
        for sentence in sentences:
            if side_effect_text.lower() in sentence.lower():
                return sentence.strip()
        
        # Fallback to character-based context
        return context
    
    def _detect_severity(self, context: str) -> Optional[str]:
        """Detect severity indicators in context."""
        context_lower = context.lower()
        
        for severity, pattern in self._severity_patterns.items():
            if re.search(pattern, context_lower):
                return severity
        
        return None
    
    def _normalize_side_effect(self, side_effect: str) -> str:
        """Normalize side effect name to consistent format."""
        side_effect_lower = side_effect.lower().strip()
        
        # Handle common synonyms and variations
        synonyms = {
            'stomach pain': 'abdominal pain',
            'stomach cramps': 'abdominal pain',
            'gastric discomfort': 'abdominal pain',
            'tummy ache': 'abdominal pain',
            'belly pain': 'abdominal pain',
            'breakouts': 'acne',
            'pimples': 'acne',
            'zits': 'acne',
            'tiredness': 'fatigue',
            'exhaustion': 'fatigue',
            'sleepiness': 'fatigue',
            'hair thinning': 'hair loss',
            'balding': 'hair loss',
            'alopecia': 'hair loss',
            'sleep problems': 'insomnia',
            'sleeplessness': 'insomnia',
            'can\'t sleep': 'insomnia',
            'headaches': 'headache'  # Handle plural form
        }
        
        return synonyms.get(side_effect_lower, side_effect_lower)
    
    def _deduplicate_mentions(self, mentions: List[SideEffectMention]) -> List[SideEffectMention]:
        """Remove duplicate and overlapping mentions."""
        if not mentions:
            return []
        
        # Sort by position (using context sentence as proxy)
        mentions.sort(key=lambda m: len(m.context_sentence))
        
        deduplicated = []
        for mention in mentions:
            # Check if this mention is a duplicate
            is_duplicate = False
            for existing in deduplicated:
                # Check for same normalized name in similar context
                if (mention.normalized_name == existing.normalized_name and 
                    self._contexts_overlap(mention.context_sentence, existing.context_sentence)):
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                deduplicated.append(mention)
        
        return deduplicated
    
    def _contexts_overlap(self, context1: str, context2: str, threshold: float = 0.7) -> bool:
        """Check if two contexts overlap significantly."""
        # Simple overlap check based on common words
        words1 = set(context1.lower().split())
        words2 = set(context2.lower().split())
        
        if not words1 or not words2:
            return False
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        overlap_ratio = len(intersection) / len(union)
        return overlap_ratio >= threshold
    
    def associate_with_treatments(self, side_effects: List[SideEffectMention], 
                                treatments: List[TreatmentMention]) -> List[SideEffectMention]:
        """
        Associate side effects with nearby treatment mentions.
        
        Args:
            side_effects: List of side effect mentions
            treatments: List of treatment mentions
            
        Returns:
            List of side effects with treatment associations
        """
        if not treatments:
            return side_effects
        
        associated_side_effects = []
        
        for side_effect in side_effects:
            best_treatment = None
            best_score = 0
            
            for treatment in treatments:
                # Calculate association score based on context overlap
                score = self._calculate_association_score(side_effect, treatment)
                
                if score > best_score and score > 0.3:  # Minimum threshold
                    best_score = score
                    best_treatment = treatment.normalized_name
            
            # Create new side effect mention with treatment association
            associated_side_effect = SideEffectMention(
                side_effect=side_effect.side_effect,
                normalized_name=side_effect.normalized_name,
                associated_treatment=best_treatment,
                context_sentence=side_effect.context_sentence,
                severity_indicator=side_effect.severity_indicator
            )
            associated_side_effects.append(associated_side_effect)
        
        return associated_side_effects
    
    def _calculate_association_score(self, side_effect: SideEffectMention, 
                                   treatment: TreatmentMention) -> float:
        """
        Calculate association score between side effect and treatment.
        
        Args:
            side_effect: Side effect mention
            treatment: Treatment mention
            
        Returns:
            Association score between 0 and 1
        """
        # Check if treatment is mentioned in side effect context
        treatment_in_context = (
            treatment.treatment_name.lower() in side_effect.context_sentence.lower() or
            treatment.normalized_name.lower() in side_effect.context_sentence.lower()
        )
        
        if treatment_in_context:
            return 0.9  # High confidence for direct mention
        
        # Check for context overlap
        se_words = set(side_effect.context_sentence.lower().split())
        tr_words = set(treatment.context_sentence.lower().split())
        
        if not se_words or not tr_words:
            return 0
        
        intersection = se_words.intersection(tr_words)
        union = se_words.union(tr_words)
        
        overlap_score = len(intersection) / len(union)
        
        # Boost score if contexts are from same sentence/paragraph
        if overlap_score > 0.5:
            return min(0.8, overlap_score * 1.2)
        
        return overlap_score
    
    def get_supported_side_effects(self) -> Set[str]:
        """
        Get set of all supported side effect keywords.
        
        Returns:
            Set of side effect keywords
        """
        return set(self._keyword_to_normalized.keys())
    
    def get_side_effect_categories(self) -> Dict[str, List[str]]:
        """
        Get side effect categories and their keywords.
        
        Returns:
            Dictionary mapping categories to keyword lists
        """
        return self._side_effect_keywords.copy()