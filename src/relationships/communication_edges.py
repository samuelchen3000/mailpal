"""
Communication Edge Builder
Creates directional edges representing email communication patterns
"""

from typing import List, Dict, Any
from src.schemas.edge_schema import CommunicationEdge, EdgeType
from datetime import datetime
import dateparser


class CommunicationEdgeBuilder:
    """
    Builds directional communication edges from email data
    Creates SENDS_EMAIL, RECEIVES_EMAIL, CC_ON_EMAIL, REPLIES_TO relationships
    """
    
    def __init__(self):
        self.edges = []
    
    def build_edges_from_email(self, email_data: Dict[str, Any]) -> List[CommunicationEdge]:
        """
        Build all communication edges for a single email
        
        Args:
            email_data: Dict containing email metadata
            
        Returns:
            List of CommunicationEdge objects
        """
        edges = []
        
        sender_email = email_data.get("from", "")
        sender_id = self._email_to_node_id(sender_email)
        email_id = email_data.get("message_id")
        subject = email_data.get("subject", "")
        thread_id = email_data.get("thread_id")
        timestamp = self._parse_timestamp(email_data.get("date"))
        
        # Create SENDS_EMAIL edges (sender -> recipients)
        recipients = email_data.get("to", [])
        if isinstance(recipients, str):
            recipients = [recipients]
        
        for recipient in recipients:
            recipient_id = self._email_to_node_id(recipient)
            if recipient_id:
                # Sender -> Recipient (SENDS_EMAIL)
                edge = CommunicationEdge(
                    source=sender_id,
                    target=recipient_id,
                    edge_type=EdgeType.SENDS_EMAIL,
                    email_id=email_id,
                    subject=subject,
                    thread_id=thread_id,
                    timestamp=timestamp,
                    weight=1.0
                )
                edges.append(edge)
                
                # Also create reverse edge (RECEIVES_EMAIL) for bidirectional querying
                reverse_edge = CommunicationEdge(
                    source=recipient_id,
                    target=sender_id,
                    edge_type=EdgeType.RECEIVES_EMAIL,
                    email_id=email_id,
                    subject=subject,
                    thread_id=thread_id,
                    timestamp=timestamp,
                    weight=1.0
                )
                edges.append(reverse_edge)
        
        # Create CC edges
        cc_recipients = email_data.get("cc", [])
        if isinstance(cc_recipients, str):
            cc_recipients = [cc_recipients]
        
        for cc_recipient in cc_recipients:
            cc_id = self._email_to_node_id(cc_recipient)
            if cc_id:
                edge = CommunicationEdge(
                    source=sender_id,
                    target=cc_id,
                    edge_type=EdgeType.CC_ON_EMAIL,
                    email_id=email_id,
                    subject=subject,
                    thread_id=thread_id,
                    timestamp=timestamp,
                    weight=0.5  # Lower weight for CC vs direct recipient
                )
                edges.append(edge)
        
        # Create REPLIES_TO edge if this is a reply
        if email_data.get("in_reply_to"):
            parent_email_id = email_data["in_reply_to"]
            
            # Create edge from current email to parent email
            reply_edge = CommunicationEdge(
                source=email_id,
                target=parent_email_id,
                edge_type=EdgeType.REPLIES_TO,
                email_id=email_id,
                subject=subject,
                thread_id=thread_id,
                timestamp=timestamp,
                weight=1.0,
                metadata={"reply_type": "direct"}
            )
            edges.append(reply_edge)
        
        self.edges.extend(edges)
        return edges
    
    def build_edges_from_email_batch(self, email_list: List[Dict[str, Any]]) -> List[CommunicationEdge]:
        """Build edges for multiple emails"""
        all_edges = []
        for email_data in email_list:
            edges = self.build_edges_from_email(email_data)
            all_edges.extend(edges)
        return all_edges
    
    def compute_communication_frequency(self) -> Dict[str, int]:
        """
        Calculate communication frequency between person pairs
        Returns dict of (sender, recipient) -> count
        """
        frequency = {}
        
        for edge in self.edges:
            if edge.edge_type == EdgeType.SENDS_EMAIL:
                pair = (edge.source, edge.target)
                frequency[pair] = frequency.get(pair, 0) + 1
        
        return frequency
    
    def update_edge_weights(self):
        """
        Update edge weights based on communication frequency
        More frequent communication = higher weight
        """
        frequency = self.compute_communication_frequency()
        
        for edge in self.edges:
            if edge.edge_type == EdgeType.SENDS_EMAIL:
                pair = (edge.source, edge.target)
                edge.weight = frequency.get(pair, 1.0)
    
    def _email_to_node_id(self, email_str: str) -> str:
        """Convert email address to node ID"""
        if not email_str:
            return None
        
        # Parse email format "Name <email@example.com>" or "email@example.com"
        email_clean = email_str
        if "<" in email_str and ">" in email_str:
            email_clean = email_str.split("<")[1].split(">")[0].strip()
        
        # Generate node ID
        clean_id = email_clean.lower().replace("@", "_at_").replace(".", "_")
        return f"person_{clean_id}"
    
    def _parse_timestamp(self, date_str: str) -> datetime:
        """Parse timestamp from various formats"""
        if isinstance(date_str, datetime):
            return date_str
        
        if not date_str:
            return datetime.now()
        
        # Try parsing ISO format first
        try:
            return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        except:
            # Fall back to dateparser
            parsed = dateparser.parse(date_str)
            return parsed if parsed else datetime.now()
    
    def get_all_edges(self) -> List[CommunicationEdge]:
        """Return all edges"""
        return self.edges
    
    def clear_edges(self):
        """Clear all edges"""
        self.edges = []
    