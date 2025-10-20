"""
Coordination Edge Builder
Creates directional edges representing coordination and delegation activities
"""

from typing import List, Dict, Any
from src.schemas.edge_schema import CoordinationEdge, EdgeType
from datetime import datetime
import re
import dateparser


class CoordinationEdgeBuilder:
    """
    Builds directional coordination edges from email data
    Creates COORDINATES_WITH, DELEGATES_TO, COLLABORATES_WITH relationships
    """
    
    def __init__(self):
        self.edges = []
        self.coordination_patterns = [
            r'can you (?:coordinate|handle|take care of)',
            r'(?:coordinating|managing|overseeing)',
            r'@\w+\s*-',  # Mentions like "@David -"
            r'(?:sync up|follow up|touch base)',
            r'let me know',
            r'keep.*(?:updated|informed)',
            r'(?:i\'ll|i will).*(?:handle|coordinate|manage)'
        ]
    
    def build_edges_from_email(self, email_data: Dict[str, Any]) -> List[CoordinationEdge]:
        """
        Extract coordination edges from email content
        
        Args:
            email_data: Dict containing email metadata and body
            
        Returns:
            List of CoordinationEdge objects
        """
        edges = []
        
        sender_email = email_data.get("from", "")
        sender_id = self._email_to_node_id(sender_email)
        subject = email_data.get("subject", "")
        body = email_data.get("body", "")
        email_id = email_data.get("message_id")
        timestamp = self._parse_timestamp(email_data.get("date"))
        
        # Check if email contains coordination content
        if not self._contains_coordination_content(subject, body):
            return edges
        
        recipients = email_data.get("to", [])
        if isinstance(recipients, str):
            recipients = [recipients]
        
        # Extract mentions (people tagged with @name)
        mentions = self._extract_mentions(body)
        coordination_type = self._classify_coordination_type(subject, body)
        activity_type = self._identify_activity(subject, body)
        
        # Create coordination edges for direct recipients
        for recipient in recipients:
            recipient_id = self._email_to_node_id(recipient)
            if recipient_id:
                edge = CoordinationEdge(
                    source=sender_id,
                    target=recipient_id,
                    edge_type=coordination_type,
                    activity_id=email_id,
                    activity_type=activity_type,
                    timestamp=timestamp,
                    weight=1.0,
                    metadata={
                        "has_mentions": len(mentions) > 0,
                        "subject": subject
                    }
                )
                edges.append(edge)
        
        # Create edges for mentioned people (delegations)
        for mention in mentions:
            mention_id = self._mention_to_node_id(mention)
            if mention_id:
                edge = CoordinationEdge(
                    source=sender_id,
                    target=mention_id,
                    edge_type=EdgeType.DELEGATES_TO,
                    activity_id=email_id,
                    activity_type=activity_type,
                    context=self._extract_mention_context(body, mention),
                    timestamp=timestamp,
                    weight=1.0,
                    metadata={"subject": subject}
                )
                edges.append(edge)
        
        self.edges.extend(edges)
        return edges
    
    def _contains_coordination_content(self, subject: str, body: str) -> bool:
        """Check if email contains coordination language"""
        content = (subject + " " + body).lower()
        return any(re.search(pattern, content, re.IGNORECASE) 
                   for pattern in self.coordination_patterns)
    
    def _classify_coordination_type(self, subject: str, body: str) -> EdgeType:
        """Classify the type of coordination action"""
        content = (subject + " " + body).lower()
        
        if re.search(r'can you (?:coordinate|handle)', content):
            return EdgeType.DELEGATES_TO
        elif re.search(r'(?:i\'ll|i will).*(?:coordinate|handle)', content):
            return EdgeType.COORDINATES_ACTIVITY
        elif re.search(r'sync up|touch base|follow up', content):
            return EdgeType.COLLABORATES_WITH
        elif re.search(r'keep.*(?:updated|informed)', content):
            return EdgeType.UPDATES
        elif re.search(r'let me know|confirm', content):
            return EdgeType.REQUESTS_CONFIRMATION
        
        return EdgeType.COORDINATES_WITH
    
    def _identify_activity(self, subject: str, body: str) -> str:
        """Identify what activity is being coordinated"""
        content = (subject + " " + body).lower()
        
        if "delivery" in content:
            return "delivery"
        elif "pickup" in content:
            return "pickup"
        elif "meeting" in content or "schedule" in content:
            return "meeting"
        elif "interview" in content:
            return "interview"
        elif "order" in content or "invoice" in content:
            return "procurement"
        elif "inventory" in content:
            return "inventory"
        else:
            return "general"
    
    def _extract_mentions(self, text: str) -> List[str]:
        """Extract @mentions from text"""
        # Look for @Name patterns
        pattern = r'@(\w+(?:\.\w+)?)'
        matches = re.findall(pattern, text)
        return matches
    
    def _extract_mention_context(self, text: str, mention: str) -> str:
        """Extract the context around a mention"""
        # Find the sentence containing the mention
        pattern = f'@{mention}[^.!?]*[.!?]'
        match = re.search(pattern, text, re.IGNORECASE)
        
        if match:
            return match.group(0).strip()
        
        return ""
    
    def _mention_to_node_id(self, mention: str) -> str:
        """Convert @mention to node ID"""
        if not mention:
            return None
        
        # Simple conversion - in production, map to actual email
        clean_id = mention.lower().replace(".", "_")
        return f"person_mention_{clean_id}"
    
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
    
    def get_all_edges(self) -> List[CoordinationEdge]:
        """Return all edges"""
        return self.edges
    
    def clear_edges(self):
        """Clear all edges"""
        self.edges = []