"""
Procurement Edge Builder
Creates directional edges representing buying, selling, and vendor management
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

from schemas.edge_schema import ProcurementEdge, EdgeType


class ProcurementEdgeBuilder:
    """
    Builds directional procurement edges from email and order data
    Creates REQUESTS_QUOTE, PLACES_ORDER, CONFIRMS_ORDER, NEGOTIATES_WITH relationships
    """
    
    def __init__(self):
        self.edges = []
        self.procurement_patterns = [
            r'(?:order|purchase|buy|quote)',
            r'(?:pricing|price|cost)',
            r'(?:delivery|ship|deliver)',
            r'(?:invoice|payment)',
            r'(?:supplier|vendor)'
        ]
    
    def build_edges_from_email(self, email_data: Dict[str, Any]) -> List[ProcurementEdge]:
        """
        Extract procurement edges from email content
        
        Args:
            email_data: Dict containing email metadata and body
            
        Returns:
            List of ProcurementEdge objects
        """
        edges = []
        
        sender_email = email_data.get("from", "")
        sender_id = self._email_to_node_id(sender_email)
        subject = email_data.get("subject", "")
        body = email_data.get("body", "")
        email_id = email_data.get("message_id")
        timestamp = self._parse_timestamp(email_data.get("date"))
        
        # Check if email contains procurement content
        if not self._contains_procurement_content(subject, body):
            return edges
        
        recipients = email_data.get("to", [])
        if isinstance(recipients, str):
            recipients = [recipients]
        
        # Extract procurement details
        amount = self._extract_amount(body)
        items = self._extract_items(body)
        procurement_type = self._classify_procurement_type(subject, body)
        
        # Create procurement edges
        for recipient in recipients:
            recipient_id = self._email_to_node_id(recipient)
            if recipient_id:
                edge = ProcurementEdge(
                    source=sender_id,
                    target=recipient_id,
                    edge_type=procurement_type,
                    order_id=email_id,
                    amount=amount,
                    items=items,
                    timestamp=timestamp,
                    weight=1.0,
                    metadata={
                        "subject": subject,
                        "organizations": self._extract_organizations(sender_email, recipient)
                    }
                )
                edges.append(edge)
        
        self.edges.extend(edges)
        return edges
    
    def build_edges_from_order_data(self, order: Dict[str, Any], 
                                    buyer_email: str) -> List[ProcurementEdge]:
        """
        Build procurement edges from structured order data
        
        Args:
            order: Dict containing order details from metadata
            buyer_email: Email of the buyer/requester
            
        Returns:
            List of ProcurementEdge objects
        """
        edges = []
        
        buyer_id = self._email_to_node_id(buyer_email)
        supplier_name = order.get("supplier", "")
        supplier_id = self._normalize_org_id(supplier_name)
        
        # Create PLACES_ORDER edge
        edge = ProcurementEdge(
            source=buyer_id,
            target=supplier_id,
            edge_type=EdgeType.PLACES_ORDER,
            order_id=f"order_{supplier_name.lower().replace(' ', '_')}",
            amount=self._parse_amount(order.get("total", "0")),
            items=order.get("items", []),
            status="confirmed",
            timestamp=self._parse_timestamp(order.get("delivery_date") or order.get("pickup_date")),
            weight=1.0,
            metadata={
                "supplier": supplier_name,
                "delivery_method": "delivery" if "delivery_date" in order else "pickup"
            }
        )
        edges.append(edge)
        
        self.edges.extend(edges)
        return edges
    
    def _contains_procurement_content(self, subject: str, body: str) -> bool:
        """Check if email contains procurement language"""
        content = (subject + " " + body).lower()
        return any(re.search(pattern, content, re.IGNORECASE) 
                   for pattern in self.procurement_patterns)
    
    def _classify_procurement_type(self, subject: str, body: str) -> EdgeType:
        """Classify the type of procurement action"""
        content = (subject + " " + body).lower()
        
        if re.search(r'\bquote\b|\bpricing\b', content):
            if "can you quote" in content or "quote us on" in content:
                return EdgeType.REQUESTS_QUOTE
            else:
                return EdgeType.PROVIDES_QUOTE
        elif "order" in content or "purchase" in content:
            if "place.*order" in content or "need to.*order" in content:
                return EdgeType.PLACES_ORDER
            elif "confirm" in content:
                return EdgeType.CONFIRMS_ORDER
        elif "proceed with" in content:
            return EdgeType.APPROVES_ORDER
        
        return EdgeType.NEGOTIATES_WITH
    
    def _extract_amount(self, text: str) -> float:
        """Extract monetary amount from text"""
        # Look for total amount patterns
        patterns = [
            r'Total:\s*\$?([\d,]+(?:\.\d{2})?)',
            r'\$\s*([\d,]+(?:\.\d{2})?)\s*total'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                amount_str = match.group(1).replace(',', '')
                try:
                    return float(amount_str)
                except:
                    pass
        
        return None
    
    def _parse_amount(self, amount_str: str) -> float:
        """Parse amount from string like '$930'"""
        if not amount_str:
            return None
        
        cleaned = str(amount_str).replace('$', '').replace(',', '').strip()
        try:
            return float(cleaned)
        except:
            return None
    
    def _extract_items(self, text: str) -> List[str]:
        """Extract list of items from text"""
        items = []
        
        # Look for bulleted lists with - or •
        bullet_pattern = r'[-•]\s*([^\n]+)'
        matches = re.findall(bullet_pattern, text)
        
        if matches:
            items = [m.strip() for m in matches if m.strip()]
        
        return items[:10]  # Limit to first 10 items
    
    def _extract_organizations(self, sender: str, recipient: str) -> Dict[str, str]:
        """Extract organization names from email addresses"""
        def get_org(email):
            if "@" in email:
                domain = email.split("@")[1] if "@" in email else ""
                if "<" in email:
                    domain = email.split("<")[1].split("@")[1].split(">")[0] if "@" in email else ""
                return domain.split(".")[0].title()
            return ""
        
        return {
            "sender_org": get_org(sender),
            "recipient_org": get_org(recipient)
        }
    
    def _normalize_org_id(self, org_name: str) -> str:
        """Convert organization name to node ID"""
        if not org_name:
            return None
        
        clean_id = org_name.lower().replace(" ", "_").replace(".", "")
        return f"org_{clean_id}"
    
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
    
    def get_all_edges(self) -> List[ProcurementEdge]:
        """Return all edges"""
        return self.edges
    
    def clear_edges(self):
        """Clear all edges"""
        self.edges = []