"""
Treatment extraction from patient discussions using spaCy and keyword matching.
"""

from typing import List, Dict, Optional, Set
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

from data.models import TreatmentMention

logger = logging.getLogger(__name__)


class TreatmentExtractor:
    """
    Extracts treatment mentions from patient discussion text.
    
    Uses spaCy NLP and predefined keyword lists for treatment identification.
    """
    
    def __init__(self, spacy_model: str = "en_core_web_sm"):
        """
        Initialize treatment extractor.
        
        Args:
            spacy_model: spaCy model name to use for NLP
        """
        self.spacy_model = spacy_model
        self._nlp = None
        self._treatment_keywords = {}
        self._keyword_to_normalized = {}
        self._initialize_nlp()
        self._load_treatment_keywords()
    
    def _initialize_nlp(self):
        """Initialize spaCy NLP model with graceful degradation."""
        try:
            import spacy
            self._nlp = spacy.load(self.spacy_model)
            logger.info(f"Loaded spaCy model: {self.spacy_model}")
        except (ImportError, OSError) as e:
            logger.warning(f"Could not load spaCy model {self.spacy_model}: {e}")
            logger.warning("Falling back to keyword-only extraction")
            self._nlp = None
    
    def _load_treatment_keywords(self):
        """Load treatment keyword lists from resources."""
        try:
            # Get the path to resources directory relative to this file
            current_dir = os.path.dirname(os.path.abspath(__file__))
            resources_path = os.path.join(current_dir, "..", "resources", "treatments.json")
            resources_path = os.path.normpath(resources_path)
            
            with open(resources_path, 'r', encoding='utf-8') as f:
                self._treatment_keywords = json.load(f)
            
            # Create reverse mapping from keywords to normalized names
            self._keyword_to_normalized = {}
            for normalized_name, keywords in self._treatment_keywords.items():
                for keyword in keywords:
                    self._keyword_to_normalized[keyword.lower()] = normalized_name
            
            logger.info(f"Loaded {len(self._treatment_keywords)} treatment categories")
            
        except (FileNotFoundError, json.JSONDecodeError) as e:
            logger.error(f"Could not load treatment keywords: {e}")
            self._treatment_keywords = {}
            self._keyword_to_normalized = {}
    
    def extract_treatments(self, text: str) -> List[TreatmentMention]:
        """
        Extract treatment mentions from text.
        
        Args:
            text: Patient discussion text to analyze
            
        Returns:
            List of TreatmentMention objects
        """
        if not text or not text.strip():
            return []
        
        logger.debug(f"Extracting treatments from text of length {len(text)}")
        
        mentions = []
        
        # Extract using keyword matching
        keyword_mentions = self._extract_by_keywords(text)
        mentions.extend(keyword_mentions)
        
        # Extract using spaCy NER if available
        if self._nlp:
            ner_mentions = self._extract_by_ner(text)
            mentions.extend(ner_mentions)
        
        # Remove duplicates and merge overlapping mentions
        mentions = self._deduplicate_mentions(mentions)
        
        logger.debug(f"Found {len(mentions)} treatment mentions")
        return mentions
    
    def _extract_by_keywords(self, text: str) -> List[TreatmentMention]:
        """Extract treatments using keyword matching."""
        mentions = []
        text_lower = text.lower()
        
        for keyword, normalized_name in self._keyword_to_normalized.items():
            # Use word boundaries to avoid partial matches
            pattern = r'\b' + re.escape(keyword) + r'\b'
            
            for match in re.finditer(pattern, text_lower):
                start_pos = match.start()
                end_pos = match.end()
                
                # Extract context sentence
                context = self._extract_context_sentence(text, start_pos, end_pos)
                
                mention = TreatmentMention(
                    treatment_name=text[start_pos:end_pos],
                    normalized_name=normalized_name,
                    context_sentence=context,
                    position=start_pos,
                    confidence=0.8  # High confidence for keyword matches
                )
                mentions.append(mention)
        
        return mentions
    
    def _extract_by_ner(self, text: str) -> List[TreatmentMention]:
        """Extract treatments using spaCy named entity recognition."""
        mentions = []
        
        try:
            doc = self._nlp(text)
            
            for ent in doc.ents:
                # Look for entities that might be treatments
                if ent.label_ in ['PRODUCT', 'ORG', 'PERSON']:  # Common labels for drug names
                    entity_text = ent.text.lower()
                    
                    # Check if this entity matches any known treatment
                    normalized_name = self._keyword_to_normalized.get(entity_text)
                    if normalized_name:
                        context = self._extract_context_sentence(text, ent.start_char, ent.end_char)
                        
                        mention = TreatmentMention(
                            treatment_name=ent.text,
                            normalized_name=normalized_name,
                            context_sentence=context,
                            position=ent.start_char,
                            confidence=0.6  # Lower confidence for NER matches
                        )
                        mentions.append(mention)
        
        except Exception as e:
            logger.warning(f"Error in NER extraction: {e}")
        
        return mentions
    
    def _extract_context_sentence(self, text: str, start_pos: int, end_pos: int, 
                                 context_chars: int = 50) -> str:
        """
        Extract context sentence around treatment mention.
        
        Args:
            text: Full text
            start_pos: Start position of treatment mention
            end_pos: End position of treatment mention
            context_chars: Number of characters to include on each side
            
        Returns:
            Context sentence containing the treatment mention
        """
        # Calculate context boundaries
        context_start = max(0, start_pos - context_chars)
        context_end = min(len(text), end_pos + context_chars)
        
        # Extract context
        context = text[context_start:context_end].strip()
        
        # Try to find sentence boundaries
        sentences = re.split(r'[.!?]+', context)
        
        # Find the sentence containing the treatment
        treatment_text = text[start_pos:end_pos]
        for sentence in sentences:
            if treatment_text.lower() in sentence.lower():
                return sentence.strip()
        
        # Fallback to character-based context
        return context
    
    def _deduplicate_mentions(self, mentions: List[TreatmentMention]) -> List[TreatmentMention]:
        """Remove duplicate and overlapping mentions."""
        if not mentions:
            return []
        
        # Sort by position
        mentions.sort(key=lambda m: m.position)
        
        deduplicated = []
        for mention in mentions:
            # Check if this mention overlaps with any existing mention
            is_duplicate = False
            for existing in deduplicated:
                # Check for overlap (within 10 characters)
                if abs(mention.position - existing.position) <= 10:
                    # Keep the one with higher confidence
                    if mention.confidence > existing.confidence:
                        deduplicated.remove(existing)
                        deduplicated.append(mention)
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                deduplicated.append(mention)
        
        return deduplicated
    
    def normalize_treatment_names(self, treatments: List[str]) -> List[str]:
        """
        Normalize treatment names to consistent format.
        
        Args:
            treatments: List of treatment names to normalize
            
        Returns:
            List of normalized treatment names
        """
        normalized = []
        for treatment in treatments:
            treatment_lower = treatment.lower().strip()
            normalized_name = self._keyword_to_normalized.get(treatment_lower, treatment_lower)
            normalized.append(normalized_name)
        
        return normalized
    
    def load_treatment_keywords(self) -> Dict[str, List[str]]:
        """
        Load treatment keyword lists from resources.
        
        Returns:
            Dictionary mapping normalized names to keyword variants
        """
        return self._treatment_keywords.copy()
    
    def get_supported_treatments(self) -> Set[str]:
        """
        Get set of all supported normalized treatment names.
        
        Returns:
            Set of normalized treatment names
        """
        return set(self._treatment_keywords.keys())