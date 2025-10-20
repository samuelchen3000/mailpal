"""
spaCy NLP Processor
Wrapper for spaCy pipeline with email-specific processing
"""

import spacy
from typing import List, Dict, Any, Set, Tuple
from spacy.tokens import Doc
import re


class SpacyProcessor:
    """
    Handles NLP processing using spaCy for entity extraction
    Optimized for email text processing
    """
    
    def __init__(self, model_name: str = "en_core_web_sm"):
        """Initialize spaCy model"""
        try:
            self.nlp = spacy.load(model_name)
        except OSError:
            print(f"Model {model_name} not found. Downloading...")
            spacy.cli.download(model_name)
            self.nlp = spacy.load(model_name)
        
        # Add custom pipeline components if needed
        self._add_email_patterns()
    
    def _add_email_patterns(self):
        """Add email-specific patterns to the NER pipeline"""
        # Could add custom entity rulers here for email-specific entities
        pass
    
    def process_text(self, text: str) -> Doc:
        """Process text through spaCy pipeline"""
        return self.nlp(text)
    
    def extract_persons(self, doc: Doc) -> List[Dict[str, Any]]:
        """
        Extract person entities from processed document
        Returns list of person entities with context
        """
        persons = []
        seen = set()
        
        for ent in doc.ents:
            if ent.label_ == "PERSON" and ent.text.strip():
                # Normalize the name
                normalized = self._normalize_name(ent.text)
                if normalized and normalized not in seen:
                    persons.append({
                        "text": ent.text,
                        "normalized": normalized,
                        "start": ent.start_char,
                        "end": ent.end_char,
                        "confidence": 1.0  # spaCy doesn't provide confidence scores
                    })
                    seen.add(normalized)
        
        return persons
    
    def extract_organizations(self, doc: Doc) -> List[Dict[str, Any]]:
        """
        Extract organization entities from processed document
        """
        orgs = []
        seen = set()
        
        for ent in doc.ents:
            if ent.label_ == "ORG" and ent.text.strip():
                normalized = ent.text.strip()
                if normalized not in seen:
                    orgs.append({
                        "text": ent.text,
                        "normalized": normalized,
                        "start": ent.start_char,
                        "end": ent.end_char,
                        "confidence": 1.0
                    })
                    seen.add(normalized)
        
        return orgs
    
    def extract_dates(self, doc: Doc) -> List[Dict[str, Any]]:
        """
        Extract date/time entities from processed document
        """
        dates = []
        
        for ent in doc.ents:
            if ent.label_ in ["DATE", "TIME"]:
                dates.append({
                    "text": ent.text,
                    "label": ent.label_,
                    "start": ent.start_char,
                    "end": ent.end_char
                })
        
        return dates
    
    def extract_email_addresses(self, text: str) -> List[str]:
        """
        Extract email addresses using regex
        spaCy doesn't have a built-in entity type for emails
        """
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        return list(set(re.findall(email_pattern, text)))
    
    def extract_mentions(self, text: str) -> List[str]:
        """
        Extract @mentions from text
        Common in collaborative email chains
        """
        mention_pattern = r'@([A-Za-z0-9_.-]+)'
        mentions = re.findall(mention_pattern, text)
        return list(set(mentions))
    
    def extract_noun_chunks(self, doc: Doc) -> List[str]:
        """
        Extract noun chunks that might represent concepts/topics
        """
        return [chunk.text.strip() for chunk in doc.noun_chunks if len(chunk.text.strip()) > 2]
    
    def _normalize_name(self, name: str) -> str:
        """
        Normalize person names for consistent matching
        Removes titles, extra whitespace, etc.
        """
        # Remove common titles
        titles = ["mr", "mrs", "ms", "dr", "prof", "sr", "jr"]
        name = name.strip().lower()
        
        words = name.split()
        words = [w for w in words if w not in titles and w not in [".", ","]]
        
        return " ".join(words).title()
    
    def analyze_sentence_structure(self, doc: Doc) -> List[Dict[str, Any]]:
        """
        Analyze sentence structure to identify relationships
        Useful for finding subject-verb-object patterns
        """
        structures = []
        
        for sent in doc.sents:
            # Find root verb
            root = [token for token in sent if token.dep_ == "ROOT"]
            if root:
                root_verb = root[0]
                
                # Find subject
                subjects = [child for child in root_verb.children if child.dep_ in ["nsubj", "nsubjpass"]]
                
                # Find objects
                objects = [child for child in root_verb.children if child.dep_ in ["dobj", "pobj"]]
                
                if subjects and objects:
                    structures.append({
                        "sentence": sent.text,
                        "verb": root_verb.text,
                        "subjects": [s.text for s in subjects],
                        "objects": [o.text for o in objects]
                    })
        
        return structures
    
    def extract_action_items(self, doc: Doc) -> List[Dict[str, Any]]:
        """
        Extract potential action items based on linguistic patterns
        Looks for imperative verbs, modal verbs + infinitives, etc.
        """
        action_items = []
        
        # Patterns that indicate action items
        action_patterns = [
            "please", "need to", "should", "must", "have to", "will",
            "can you", "could you", "would you"
        ]
        
        for sent in doc.sents:
            sent_text = sent.text.lower()
            
            # Check if sentence contains action indicators
            if any(pattern in sent_text for pattern in action_patterns):
                # Look for verb phrases
                root = [token for token in sent if token.dep_ == "ROOT"]
                if root and root[0].pos_ == "VERB":
                    action_items.append({
                        "text": sent.text.strip(),
                        "verb": root[0].text,
                        "start": sent.start_char,
                        "end": sent.end_char
                    })
        
        return action_items
    
    def get_entity_context(self, doc: Doc, entity_start: int, entity_end: int, 
                          window: int = 50) -> str:
        """
        Get surrounding context for an entity
        Useful for understanding entity relationships
        """
        start_idx = max(0, entity_start - window)
        end_idx = min(len(doc.text), entity_end + window)
        return doc.text[start_idx:end_idx]