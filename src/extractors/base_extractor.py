"""
Base Extractor Abstract Class
Defines interface for all entity extractors
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any
from src.schemas.node_schema import BaseNode


class BaseExtractor(ABC):
    """
    Abstract base class for all entity extractors
    Ensures consistent interface across different extractor types
    """
    
    def __init__(self, nlp_processor=None, pattern_matcher=None):
        """
        Initialize extractor with NLP tools
        
        Args:
            nlp_processor: SpacyProcessor instance
            pattern_matcher: PatternMatcher instance
        """
        self.nlp_processor = nlp_processor
        self.pattern_matcher = pattern_matcher
        self.extracted_entities = []
    
    @abstractmethod
    def extract(self, email_data: Dict[str, Any]) -> List[BaseNode]:
        """
        Extract entities from email data
        
        Args:
            email_data: Dictionary containing email fields (subject, body, sender, etc.)
            
        Returns:
            List of extracted node entities
        """
        pass
    
    @abstractmethod
    def get_node_type(self) -> str:
        """Return the node type this extractor produces"""
        pass
    
    def extract_batch(self, email_list: List[Dict[str, Any]]) -> List[BaseNode]:
        """
        Extract entities from multiple emails
        
        Args:
            email_list: List of email data dictionaries
            
        Returns:
            List of all extracted nodes
        """
        all_nodes = []
        for email_data in email_list:
            nodes = self.extract(email_data)
            all_nodes.extend(nodes)
        
        return all_nodes
    
    def _generate_node_id(self, entity_type: str, identifier: str) -> str:
        """
        Generate unique node ID
        
        Args:
            entity_type: Type of entity (person, org, etc.)
            identifier: Unique identifier for the entity
            
        Returns:
            Formatted node ID
        """
        # Clean identifier
        clean_id = identifier.lower().replace(" ", "_").replace("@", "_at_")
        return f"{entity_type}_{clean_id}"
    
    def _extract_from_field(self, text: str, field_name: str) -> List[Any]:
        """
        Helper method to extract entities from a text field
        Can be overridden by subclasses
        """
        if not text:
            return []
        
        # Process with NLP if available
        if self.nlp_processor:
            doc = self.nlp_processor.process_text(text)
            return self._process_doc(doc, field_name)
        
        return []
    
    @abstractmethod
    def _process_doc(self, doc, field_name: str) -> List[Any]:
        """
        Process spaCy doc to extract specific entities
        Must be implemented by subclasses
        """
        pass
    
    def clear_cache(self):
        """Clear cached entities"""
        self.extracted_entities = []