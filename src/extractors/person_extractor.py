"""
Person Entity Extractor
Extracts person entities from email data
"""

from typing import List, Dict, Any
from src.extractors.base_extractor import BaseExtractor
from src.schemas.node_schema import PersonNode, NodeType
from datetime import datetime


class PersonExtractor(BaseExtractor):
    """
    Extracts person entities from emails using:
    1. Email headers (from, to, cc)
    2. NER from email body
    3. @mentions
    """
    
    def __init__(self, nlp_processor=None, pattern_matcher=None):
        super().__init__(nlp_processor, pattern_matcher)
        self.person_cache = {}  # Cache to track unique persons
    
    def get_node_type(self) -> str:
        return NodeType.PERSON
    
    def extract(self, email_data: Dict[str, Any]) -> List[PersonNode]:
        """
        Extract person entities from email
        
        Args:
            email_data: Dict with keys: from, to, cc, subject, body, date
            
        Returns:
            List of PersonNode objects
        """
        persons = []
        
        # Extract from email headers
        persons.extend(self._extract_from_headers(email_data))
        
        # Extract from email body using NLP
        if email_data.get("body"):
            persons.extend(self._extract_from_body(email_data["body"], email_data.get("message_id")))
        
        # Extract from @mentions
        if self.pattern_matcher and email_data.get("body"):
            persons.extend(self._extract_from_mentions(email_data["body"]))
        
        return persons
    
    def _extract_from_headers(self, email_data: Dict[str, Any]) -> List[PersonNode]:
        """Extract persons from email headers (from, to, cc)"""
        persons = []
        
        # Extract sender
        sender_email = email_data.get("from", "")
        if sender_email:
            person = self._create_person_from_email(sender_email, role="sender")
            if person:
                persons.append(person)
        
        # Extract recipients
        recipients = email_data.get("to", [])
        if isinstance(recipients, str):
            recipients = [recipients]
        
        for recipient_email in recipients:
            person = self._create_person_from_email(recipient_email, role="recipient")
            if person:
                persons.append(person)
        
        # Extract CC recipients
        cc_recipients = email_data.get("cc", [])
        if isinstance(cc_recipients, str):
            cc_recipients = [cc_recipients]
        
        for cc_email in cc_recipients:
            person = self._create_person_from_email(cc_email, role="cc_recipient")
            if person:
                persons.append(person)
        
        return persons
    
    def _extract_from_body(self, body_text: str, message_id: str = None) -> List[PersonNode]:
        """Extract persons from email body using NLP"""
        if not self.nlp_processor:
            return []
        
        persons = []
        doc = self.nlp_processor.process_text(body_text)
        person_entities = self.nlp_processor.extract_persons(doc)
        
        for entity in person_entities:
            node_id = self._generate_node_id("person", entity["normalized"])
            
            # Check if person already in cache
            if node_id in self.person_cache:
                # Update mention count
                self.person_cache[node_id].mentions_count += 1
                continue
            
            person_node = PersonNode(
                node_id=node_id,
                label=entity["text"],
                full_name=entity["normalized"],
                mentions_count=1,
                metadata={
                    "extracted_from": "body_ner",
                    "message_id": message_id,
                    "confidence": entity.get("confidence", 1.0)
                }
            )
            
            self.person_cache[node_id] = person_node
            persons.append(person_node)
        
        return persons
    
    def _extract_from_mentions(self, body_text: str) -> List[PersonNode]:
        """Extract persons from @mentions"""
        persons = []
        mentions = self.pattern_matcher.patterns["mention"].findall(body_text)
        
        for mention in mentions:
            # Try to resolve mention to full name/email
            node_id = self._generate_node_id("person", mention)
            
            if node_id in self.person_cache:
                self.person_cache[node_id].mentions_count += 1
                continue
            
            person_node = PersonNode(
                node_id=node_id,
                label=f"@{mention}",
                full_name=mention,
                mentions_count=1,
                metadata={
                    "extracted_from": "mention",
                    "mention_handle": mention
                }
            )
            
            self.person_cache[node_id] = person_node
            persons.append(person_node)
        
        return persons
    
    def _create_person_from_email(self, email_str: str, role: str = None) -> PersonNode:
        """
        Create PersonNode from email address
        Handles formats like "John Doe <john@example.com>" or "john@example.com"
        """
        if not email_str or not isinstance(email_str, str):
            return None
        
        # Parse email format
        email_clean, name = self._parse_email_string(email_str)
        
        if not email_clean:
            return None
        
        node_id = self._generate_node_id("person", email_clean)
        
        # Check cache
        if node_id in self.person_cache:
            # Update role if not set
            cached_person = self.person_cache[node_id]
            if role and not cached_person.role:
                cached_person.role = role
            return None  # Already exists, don't add duplicate
        
        # Create new person node
        person_node = PersonNode(
            node_id=node_id,
            label=name or email_clean,
            full_name=name or email_clean.split("@")[0].replace(".", " ").title(),
            email_address=email_clean,
            role=role,
            metadata={
                "extracted_from": "email_header"
            }
        )
        
        self.person_cache[node_id] = person_node
        return person_node
    
    def _parse_email_string(self, email_str: str) -> tuple:
        """
        Parse email string to extract email and name
        
        Returns:
            (email, name) tuple
        """
        email_str = email_str.strip()
        
        # Format: "Name <email@example.com>"
        if "<" in email_str and ">" in email_str:
            name = email_str.split("<")[0].strip()
            email = email_str.split("<")[1].split(">")[0].strip()
            return email, name
        
        # Format: "email@example.com"
        elif "@" in email_str:
            return email_str, None
        
        return None, None
    
    def _process_doc(self, doc, field_name: str) -> List[Any]:
        """Process spaCy doc for person entities"""
        return self.nlp_processor.extract_persons(doc)
    
    def get_all_persons(self) -> List[PersonNode]:
        """Return all cached persons"""
        return list(self.person_cache.values())