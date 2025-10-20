"""
Scheduling/Event Entity Extractor
Extracts meetings, appointments, deliveries, and scheduled events from email content
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
import hashlib
import re

# Adjust imports based on folder structure
# extractors/ and relationship/ are at same level
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from extractors.base_extractor import BaseExtractor
from schemas.node_schema import EventNode, MeetingNode, DeliveryNode, NodeType


class SchedulingExtractor(BaseExtractor):
    """
    Extracts scheduling-related entities using:
    1. Pattern matching for dates, times, locations
    2. NLP for event detection
    3. Calendar integration hints
    """
    
    def __init__(self, nlp_processor=None, pattern_matcher=None):
        super().__init__(nlp_processor, pattern_matcher)
        self.event_cache = {}
        self.scheduling_patterns = {
            "meeting": r"(?:schedule|set up|arrange).*(?:meeting|call|discussion)",
            "delivery": r"(?:delivery|deliver|ship|shipping).*(?:on|by|at)",
            "pickup": r"(?:pickup|pick up|collect).*(?:at|from|between)",
            "interview": r"(?:interview|screening).*(?:scheduled|on|at)"
        }
    
    def get_node_type(self) -> str:
        return NodeType.EVENT
    
    def extract(self, email_data: Dict[str, Any]) -> List[EventNode]:
        """
        Extract scheduling/event entities from email
        
        Args:
            email_data: Dict with keys: from, to, subject, body, date, message_id
            
        Returns:
            List of EventNode, MeetingNode, or DeliveryNode objects
        """
        events = []
        subject = email_data.get("subject", "")
        body_text = email_data.get("body", "")
        
        if not body_text and not subject:
            return events
        
        full_text = f"{subject}\n{body_text}"
        
        # Extract using pattern matcher
        if self.pattern_matcher:
            events.extend(self._extract_with_patterns(full_text, email_data))
        
        # Extract using NLP
        if self.nlp_processor:
            events.extend(self._extract_with_nlp(full_text, email_data))
        
        return events
    
    def _extract_with_patterns(self, text: str, email_data: Dict[str, Any]) -> List[EventNode]:
        """Extract events using pattern matching"""
        events = []
        
        pattern_results = self.pattern_matcher.extract_all_patterns(text)
        
        # Detect event type
        event_type = self._classify_event_type(text)
        
        # Extract dates and times
        dates = pattern_results.get("dates", [])
        times = pattern_results.get("times", [])
        locations = pattern_results.get("locations", [])
        
        # If we found scheduling indicators, create event node
        if dates or self._has_scheduling_language(text):
            event_node = self._create_event_node(
                text=text,
                event_type=event_type,
                dates=dates,
                times=times,
                locations=locations,
                email_data=email_data
            )
            if event_node:
                events.append(event_node)
        
        return events
    
    def _extract_with_nlp(self, text: str, email_data: Dict[str, Any]) -> List[EventNode]:
        """Extract events using NLP analysis"""
        events = []
        
        doc = self.nlp_processor.process_text(text)
        
        # Extract date entities
        dates = [ent for ent in doc.ents if ent.label_ == "DATE"]
        times = [ent for ent in doc.ents if ent.label_ == "TIME"]
        
        if dates or self._has_scheduling_language(text):
            event_type = self._classify_event_type(text)
            event_node = self._create_event_node(
                text=text,
                event_type=event_type,
                dates=[{"text": d.text, "parsed_date": None} for d in dates],
                times=[{"text": t.text} for t in times],
                locations=[],
                email_data=email_data
            )
            if event_node:
                events.append(event_node)
        
        return events
    
    def _create_event_node(
        self,
        text: str,
        event_type: str,
        dates: List[Dict],
        times: List[Dict],
        locations: List[Dict],
        email_data: Dict[str, Any]
    ) -> Optional[EventNode]:
        """Create appropriate event node based on type"""
        
        event_id = self._generate_event_id(text, email_data.get("message_id"))
        
        if event_id in self.event_cache:
            return None
        
        # Extract event name from subject or body
        event_name = self._extract_event_name(text, event_type)
        
        # Get organizer (email sender)
        organizer_id = None
        if email_data.get("from"):
            organizer_id = self._generate_node_id("person", email_data["from"])
        
        # Get participants (email recipients)
        participants = []
        for recipient in email_data.get("to", []):
            participants.append(self._generate_node_id("person", recipient))
        
        # Parse date
        event_date = None
        if dates:
            event_date = dates[0].get("parsed_date")
        
        # Get location
        location = None
        if locations:
            location = locations[0].get("text")
        
        # Create appropriate node type based on event type
        if event_type == "meeting":
            event_node = MeetingNode(
                node_id=event_id,
                label=event_name,
                meeting_title=event_name,
                organizer=organizer_id,
                attendees=participants,
                scheduled_time=event_date or email_data.get("date"),
                location=location,
                meeting_type=self._classify_meeting_type(text),
                status="scheduled",
                metadata={
                    "message_id": email_data.get("message_id"),
                    "extracted_from": "email",
                    "date_text": dates[0].get("text") if dates else None
                }
            )
        elif event_type == "delivery":
            event_node = DeliveryNode(
                node_id=event_id,
                label=event_name,
                delivery_id=event_id,
                origin=self._extract_origin(text),
                destination=location or "Unknown",
                scheduled_date=event_date or email_data.get("date"),
                status="scheduled",
                metadata={
                    "message_id": email_data.get("message_id"),
                    "extracted_from": "email"
                }
            )
        else:
            # Generic event
            event_node = EventNode(
                node_id=event_id,
                label=event_name,
                event_name=event_name,
                event_date=event_date,
                location=location,
                participants=participants,
                status="scheduled",
                metadata={
                    "message_id": email_data.get("message_id"),
                    "event_type": event_type,
                    "extracted_from": "email"
                }
            )
        
        self.event_cache[event_id] = event_node
        return event_node
    
    def _classify_event_type(self, text: str) -> str:
        """Classify the type of event"""
        text_lower = text.lower()
        
        for event_type, pattern in self.scheduling_patterns.items():
            if re.search(pattern, text_lower):
                return event_type
        
        if "meeting" in text_lower or "call" in text_lower:
            return "meeting"
        elif "delivery" in text_lower or "ship" in text_lower:
            return "delivery"
        elif "interview" in text_lower:
            return "interview"
        else:
            return "general"
    
    def _classify_meeting_type(self, text: str) -> str:
        """Classify the specific type of meeting"""
        text_lower = text.lower()
        
        if "interview" in text_lower:
            return "interview"
        elif "standup" in text_lower or "stand-up" in text_lower:
            return "standup"
        elif "review" in text_lower:
            return "review"
        elif "planning" in text_lower:
            return "planning"
        else:
            return "general"
    
    def _extract_event_name(self, text: str, event_type: str) -> str:
        """Extract or generate event name"""
        # Try to find event name in quotes
        quoted = re.search(r'"([^"]+)"', text)
        if quoted:
            return quoted.group(1)
        
        # Use first line or subject-like text
        lines = text.split("\n")
        if lines:
            first_line = lines[0].strip()
            if first_line and len(first_line) < 100:
                return first_line
        
        # Generate generic name based on type
        return f"{event_type.title()} Event"
    
    def _extract_origin(self, text: str) -> str:
        """Extract origin/source location for deliveries"""
        # Look for "from X" patterns
        match = re.search(r'from\s+([A-Z][^,\n.]+)', text)
        if match:
            return match.group(1).strip()
        return "Unknown"
    
    def _has_scheduling_language(self, text: str) -> bool:
        """Check if text contains scheduling-related language"""
        keywords = [
            "schedule", "meeting", "appointment", "delivery", "pickup",
            "interview", "call", "arrange", "set up", "book"
        ]
        text_lower = text.lower()
        return any(kw in text_lower for kw in keywords)
    
    def _generate_event_id(self, text: str, message_id: str) -> str:
        """Generate unique event ID"""
        unique_str = f"{text[:50]}_{message_id}"
        event_hash = hashlib.md5(unique_str.encode()).hexdigest()[:8]
        return f"event_{event_hash}"
    
    def get_all_events(self) -> List[EventNode]:
        """Return all cached events"""
        return list(self.event_cache.values())
    
    def _process_doc(self, doc, field_name: str) -> List[Any]:
        """Process spaCy doc for events"""
        # Extract date/time entities
        return [ent for ent in doc.ents if ent.label_ in ["DATE", "TIME", "EVENT"]]