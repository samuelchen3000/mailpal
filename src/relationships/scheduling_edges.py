"""
Scheduling Edge Builder
Creates directional edges representing scheduling and meeting coordination
"""

from typing import List, Dict, Any
from datetime import datetime
import re
import dateparser

# Adjust imports based on folder structure
# relationship/ and schemas/ are at same level
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from schemas.edge_schema import EventEdge, EdgeType


class SchedulingEdgeBuilder:
    """
    Builds directional scheduling edges from email and calendar data
    Creates SCHEDULES_MEETING, SCHEDULES_WITH, COORDINATES_EVENT relationships
    """
    
    def __init__(self):
        self.edges = []
        self.scheduling_patterns = [
            r'schedule.*(?:meeting|call|interview)',
            r'(?:can|let\'s).*meet',
            r'available.*(?:time|date)',
            r'(?:interview|meeting).*(?:at|on)',
            r'delivery.*(?:at|on|by)',
            r'pickup.*(?:at|on|between)'
        ]
    
    def build_edges_from_email(self, email_data: Dict[str, Any]) -> List[EventEdge]:
        """
        Extract scheduling edges from email content
        
        Args:
            email_data: Dict containing email metadata and body
            
        Returns:
            List of EventEdge objects
        """
        edges = []
        
        sender_email = email_data.get("from", "")
        sender_id = self._email_to_node_id(sender_email)
        subject = email_data.get("subject", "")
        body = email_data.get("body", "")
        email_id = email_data.get("message_id")
        timestamp = self._parse_timestamp(email_data.get("date"))
        
        # Check if email contains scheduling language
        if not self._contains_scheduling_content(subject, body):
            return edges
        
        recipients = email_data.get("to", [])
        if isinstance(recipients, str):
            recipients = [recipients]
        
        # Extract scheduling details
        scheduled_time = self._extract_datetime(body)
        location = self._extract_location(body)
        
        # Create scheduling edges
        for recipient in recipients:
            recipient_id = self._email_to_node_id(recipient)
            if recipient_id:
                edge = EventEdge(
                    source=sender_id,
                    target=recipient_id,
                    edge_type=EdgeType.SCHEDULES_WITH,
                    event_id=email_id,
                    scheduled_time=scheduled_time,
                    location=location,
                    timestamp=timestamp,
                    weight=1.0,
                    metadata={
                        "scheduling_type": self._classify_scheduling_type(subject, body),
                        "subject": subject
                    }
                )
                edges.append(edge)
        
        self.edges.extend(edges)
        return edges
    
    def build_edges_from_calendar_event(self, event_data: Dict[str, Any]) -> List[EventEdge]:
        """
        Build scheduling edges from calendar event data
        
        Args:
            event_data: Dict containing event details
            
        Returns:
            List of EventEdge objects
        """
        edges = []
        
        organizer_id = self._email_to_node_id(event_data.get("organizer"))
        event_id = event_data.get("event_id")
        event_name = event_data.get("name")
        start_time = self._parse_timestamp(event_data.get("date"))
        location = event_data.get("location")
        
        attendees = event_data.get("attendees", [])
        
        for attendee in attendees:
            attendee_id = self._email_to_node_id(attendee)
            if attendee_id:
                edge = EventEdge(
                    source=organizer_id,
                    target=attendee_id,
                    edge_type=EdgeType.SCHEDULES_MEETING,
                    event_id=event_id,
                    scheduled_time=start_time,
                    location=location,
                    timestamp=start_time,
                    weight=1.0,
                    metadata={"event_name": event_name}
                )
                edges.append(edge)
        
        self.edges.extend(edges)
        return edges
    
    def build_edges_from_metadata_events(self, events: List[Dict[str, Any]]) -> List[EventEdge]:
        """
        Build scheduling edges from metadata events list
        
        Args:
            events: List of event dicts from metadata
            
        Returns:
            List of EventEdge objects
        """
        edges = []
        
        for event in events:
            # Use a generic organizer if not specified
            organizer_id = "person_organizer"
            event_node_id = "event_" + event["name"].lower().replace(" ", "_")
            
            edge = EventEdge(
                source=organizer_id,
                target=event_node_id,
                edge_type=EdgeType.COORDINATES_EVENT,
                event_id=event["name"],
                scheduled_time=self._parse_timestamp(event.get("date")),
                location=event.get("location"),
                timestamp=self._parse_timestamp(event.get("date")),
                weight=1.0,
                metadata={"event_name": event["name"]}
            )
            edges.append(edge)
        
        self.edges.extend(edges)
        return edges
    
    def _contains_scheduling_content(self, subject: str, body: str) -> bool:
        """Check if email contains scheduling language"""
        content = (subject + " " + body).lower()
        return any(re.search(pattern, content, re.IGNORECASE) 
                   for pattern in self.scheduling_patterns)
    
    def _classify_scheduling_type(self, subject: str, body: str) -> str:
        """Classify the type of scheduling"""
        content = (subject + " " + body).lower()
        
        if "interview" in content:
            return "interview"
        elif "delivery" in content:
            return "delivery"
        elif "pickup" in content:
            return "pickup"
        elif "meeting" in content:
            return "meeting"
        else:
            return "general"
    
    def _extract_datetime(self, text: str) -> datetime:
        """Extract datetime from text (simplified)"""
        # Look for date patterns
        date_patterns = [
            r'(?:Oct(?:ober)?)\s+(\d{1,2})',
            r'(\d{1,2})\s*(?:AM|PM)',
            r'(?:at|@)\s*(\d{1,2}(?::\d{2})?)\s*(?:AM|PM)?'
        ]
        
        # This is simplified - in production use dateparser or similar
        return None
    
    def _extract_location(self, text: str) -> str:
        """Extract location from text"""
        # Look for location patterns
        location_patterns = [
            r'(?:at|@)\s+([A-Z][^.!?]*(?:Street|Drive|Avenue|Road|Building|Warehouse|Hotel))',
            r'(?:deliver to|pickup at|location:)\s*([^.\n]+)'
        ]
        
        for pattern in location_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _email_to_node_id(self, email_str: str) -> str:
        """Convert email address to node ID"""
        if not email_str:
            return None
        
        email_clean = email_str
        if "<" in email_str and ">" in email_str:
            email_clean = email_str.split("<")[1].split(">")[0].strip()
        
        clean_id = email_clean.lower().replace("@", "_at_").replace(".", "_")
        return f"person_{clean_id}"
    
    def _parse_timestamp(self, date_str: Any) -> datetime:
        """Parse timestamp from various formats"""
        if isinstance(date_str, datetime):
            return date_str
        
        if not date_str:
            return datetime.now()
        
        try:
            return datetime.fromisoformat(str(date_str).replace('Z', '+00:00'))
        except:
            parsed = dateparser.parse(str(date_str))
            return parsed if parsed else datetime.now()
    
    def get_all_edges(self) -> List[EventEdge]:
        """Return all edges"""
        return self.edges
    
    def clear_edges(self):
        """Clear all edges"""
        self.edges = []