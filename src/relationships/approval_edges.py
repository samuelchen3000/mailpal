"""
Approval Edge Builder
Creates directional edges representing approval workflows and authorization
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

from schemas.edge_schema import ApprovalEdge, EdgeType


class ApprovalEdgeBuilder:
    """
    Builds directional approval edges from email data
    Creates REQUESTS_APPROVAL, APPROVES, AUTHORIZES, PROCESSES relationships
    """
    
    def __init__(self):
        self.edges = []
        self.approval_patterns = [
            r'approval\s*code',
            r'can you (?:approve|process)',
            r'please (?:approve|authorize)',
            r'(?:approved|confirmed)',
            r'proceed with',
            r'authorization',
            r'sign[- ]?off'
        ]
    
    def build_edges_from_email(self, email_data: Dict[str, Any]) -> List[ApprovalEdge]:
        """
        Extract approval edges from email content
        
        Args:
            email_data: Dict containing email metadata and body
            
        Returns:
            List of ApprovalEdge objects
        """
        edges = []
        
        sender_email = email_data.get("from", "")
        sender_id = self._email_to_node_id(sender_email)
        subject = email_data.get("subject", "")
        body = email_data.get("body", "")
        email_id = email_data.get("message_id")
        timestamp = self._parse_timestamp(email_data.get("date"))
        
        # Check if email contains approval content
        if not self._contains_approval_content(subject, body):
            return edges
        
        recipients = email_data.get("to", [])
        if isinstance(recipients, str):
            recipients = [recipients]
        
        cc_recipients = email_data.get("cc", [])
        if isinstance(cc_recipients, str):
            cc_recipients = [cc_recipients]
        
        # Extract approval details
        approval_code = self._extract_approval_code(body)
        approval_type = self._classify_approval_type(subject, body)
        approval_status = self._determine_status(subject, body)
        approval_category = self._categorize_approval(subject, body)
        
        # Create approval edges
        for recipient in recipients:
            recipient_id = self._email_to_node_id(recipient)
            if recipient_id:
                edge = ApprovalEdge(
                    source=sender_id,
                    target=recipient_id,
                    edge_type=approval_type,
                    approval_id=email_id,
                    approval_code=approval_code,
                    status=approval_status,
                    approval_category=approval_category,
                    timestamp=timestamp,
                    weight=1.0,
                    metadata={"subject": subject}
                )
                edges.append(edge)
        
        # Handle CC'd approvals (informational)
        for cc_recipient in cc_recipients:
            cc_id = self._email_to_node_id(cc_recipient)
            if cc_id and approval_type == EdgeType.REQUESTS_APPROVAL:
                # When someone is CC'd on an approval request, they're informed
                edge = ApprovalEdge(
                    source=sender_id,
                    target=cc_id,
                    edge_type=EdgeType.NOTIFIES_APPROVAL,
                    approval_id=email_id,
                    approval_code=approval_code,
                    status=approval_status,
                    approval_category=approval_category,
                    timestamp=timestamp,
                    weight=0.5,  # Lower weight for CC
                    metadata={
                        "notification_type": "cc_on_approval",
                        "subject": subject
                    }
                )
                edges.append(edge)
        
        self.edges.extend(edges)
        return edges
    
    def _contains_approval_content(self, subject: str, body: str) -> bool:
        """Check if email contains approval language"""
        content = (subject + " " + body).lower()
        return any(re.search(pattern, content, re.IGNORECASE) 
                   for pattern in self.approval_patterns)
    
    def _classify_approval_type(self, subject: str, body: str) -> EdgeType:
        """Classify the type of approval action"""
        content = (subject + " " + body).lower()
        
        if re.search(r'can you (?:approve|process|authorize)', content):
            return EdgeType.REQUESTS_APPROVAL
        elif re.search(r'please (?:approve|process)', content):
            return EdgeType.REQUESTS_APPROVAL
        elif re.search(r'(?:approved|proceed with|authorization granted)', content):
            return EdgeType.APPROVES
        elif "process this invoice" in content or "process this" in content:
            return EdgeType.PROCESSES
        elif "confirmed" in content:
            return EdgeType.CONFIRMS
        
        return EdgeType.REQUESTS_APPROVAL
    
    def _determine_status(self, subject: str, body: str) -> str:
        """Determine approval status"""
        content = (subject + " " + body).lower()
        
        if re.search(r'approved|proceed', content):
            return "approved"
        elif re.search(r'rejected|denied', content):
            return "rejected"
        elif re.search(r'pending|review', content):
            return "pending"
        else:
            return "requested"
    
    def _extract_approval_code(self, text: str) -> str:
        """Extract approval code from text"""
        # Look for approval code patterns like "SHB-2025-087"
        patterns = [
            r'approval\s*code:\s*([A-Z0-9-]+)',
            r'([A-Z]{2,}-\d{4}-\d{3})',
            r'authorization\s*#?\s*([A-Z0-9-]+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _categorize_approval(self, subject: str, body: str) -> str:
        """Categorize what kind of thing is being approved"""
        content = (subject + " " + body).lower()
        
        if "invoice" in content or "payment" in content:
            return "financial"
        elif "order" in content or "purchase" in content:
            return "procurement"
        elif "hire" in content or "interview" in content:
            return "hiring"
        elif "budget" in content:
            return "budget"
        elif "expense" in content:
            return "expense"
        else:
            return "general"
    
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
    
    def get_all_edges(self) -> List[ApprovalEdge]:
        """Return all edges"""
        return self.edges
    
    def clear_edges(self):
        """Clear all edges"""
        self.edges = []