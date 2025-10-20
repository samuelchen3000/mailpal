"""
Approval Entity Extractor
Extracts approval requests, authorization codes, and approval workflows from email content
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
from schemas.node_schema import ApprovalRequestNode, NodeType


class ApprovalExtractor(BaseExtractor):
    """
    Extracts approval-related entities using:
    1. Pattern matching for approval codes and keywords
    2. NLP for approval request detection
    3. Workflow state extraction
    """
    
    def __init__(self, nlp_processor=None, pattern_matcher=None):
        super().__init__(nlp_processor, pattern_matcher)
        self.approval_cache = {}
    
    def get_node_type(self) -> str:
        return NodeType.APPROVAL_REQUEST
    
    def extract(self, email_data: Dict[str, Any]) -> List[ApprovalRequestNode]:
        """
        Extract approval request entities from email
        
        Args:
            email_data: Dict with keys: from, to, subject, body, date, message_id
            
        Returns:
            List of ApprovalRequestNode objects
        """
        approvals = []
        subject = email_data.get("subject", "")
        body_text = email_data.get("body", "")
        
        if not body_text and not subject:
            return approvals
        
        full_text = f"{subject}\n{body_text}"
        
        # Extract using pattern matcher
        if self.pattern_matcher:
            approvals.extend(self._extract_with_patterns(full_text, email_data))
        
        # Extract using NLP
        if self.nlp_processor:
            approvals.extend(self._extract_with_nlp(full_text, email_data))
        
        return approvals
    
    def _extract_with_patterns(self, text: str, email_data: Dict[str, Any]) -> List[ApprovalRequestNode]:
        """Extract approval requests using pattern matching"""
        approvals = []
        
        # Check if this is an approval-related email
        if not self._is_approval_email(text):
            return approvals
        
        # Extract approval code
        approval_code = self._extract_approval_code(text)
        
        # Extract approval type
        approval_type = self._classify_approval_type(text)
        
        # Extract amount if financial approval
        amount = self._extract_amount(text)
        
        # Determine requester and approver
        requester_id = self._extract_requester(email_data)
        approver_id = self._extract_approver(email_data)
        
        # Determine status
        status = self._determine_status(text)
        
        if requester_id and approver_id:
            approval_node = self._create_approval_request_node(
                requester_id=requester_id,
                approver_id=approver_id,
                approval_code=approval_code,
                approval_type=approval_type,
                amount=amount,
                status=status,
                description=self._extract_description(text),
                email_data=email_data
            )
            if approval_node:
                approvals.append(approval_node)
        
        return approvals
    
    def _extract_with_nlp(self, text: str, email_data: Dict[str, Any]) -> List[ApprovalRequestNode]:
        """Extract approval requests using NLP"""
        approvals = []
        
        if not self._is_approval_email(text):
            return approvals
        
        doc = self.nlp_processor.process_text(text)
        
        # Look for modal verbs indicating requests (can, could, please)
        has_request = any(token.text.lower() in ["can", "could", "please", "approve"]
                         for token in doc)
        
        if has_request:
            requester_id = self._extract_requester(email_data)
            approver_id = self._extract_approver(email_data)
            
            if requester_id and approver_id:
                approval_node = self._create_approval_request_node(
                    requester_id=requester_id,
                    approver_id=approver_id,
                    approval_code=self._extract_approval_code(text),
                    approval_type=self._classify_approval_type(text),
                    amount=self._extract_amount(text),
                    status="pending",
                    description=text[:200],
                    email_data=email_data
                )
                if approval_node:
                    approvals.append(approval_node)
        
        return approvals
    
    def _create_approval_request_node(
        self,
        requester_id: str,
        approver_id: str,
        approval_code: Optional[str],
        approval_type: str,
        amount: Optional[float],
        status: str,
        description: str,
        email_data: Dict[str, Any]
    ) -> Optional[ApprovalRequestNode]:
        """Create an ApprovalRequestNode"""
        
        approval_id = self._generate_approval_id(email_data.get("message_id"))
        
        if approval_id in self.approval_cache:
            return None
        
        approval_node = ApprovalRequestNode(
            node_id=approval_id,
            label=f"Approval: {approval_type.title()}",
            request_type=approval_type,
            requester=requester_id,
            approver=approver_id,
            approval_code=approval_code,
            status=status,
            amount=amount,
            description=description,
            requested_date=email_data.get("date", datetime.now()),
            metadata={
                "message_id": email_data.get("message_id"),
                "extracted_from": "email",
                "subject": email_data.get("subject", "")
            }
        )
        
        self.approval_cache[approval_id] = approval_node
        return approval_node
    
    def _is_approval_email(self, text: str) -> bool:
        """Check if email is approval-related"""
        keywords = [
            "approval", "approve", "authorize", "authorization",
            "sign-off", "sign off", "process", "proceed with",
            "approval code", "authorization code"
        ]
        text_lower = text.lower()
        return any(kw in text_lower for kw in keywords)
    
    def _extract_approval_code(self, text: str) -> Optional[str]:
        """Extract approval/authorization code"""
        patterns = [
            r'approval\s*code:\s*([A-Z0-9-]+)',
            r'authorization\s*code:\s*([A-Z0-9-]+)',
            r'([A-Z]{2,}-\d{4}-\d{3})',  # Pattern like SHB-2025-087
            r'code:\s*([A-Z0-9-]+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        return None
    
    def _classify_approval_type(self, text: str) -> str:
        """Classify the type of approval"""
        text_lower = text.lower()
        
        if "invoice" in text_lower or "payment" in text_lower:
            return "financial"
        elif "purchase" in text_lower or "order" in text_lower:
            return "procurement"
        elif "expense" in text_lower:
            return "expense"
        elif "budget" in text_lower:
            return "budget"
        elif "hire" in text_lower or "interview" in text_lower:
            return "hiring"
        elif "contract" in text_lower:
            return "contract"
        else:
            return "general"
    
    def _extract_amount(self, text: str) -> Optional[float]:
        """Extract monetary amount from text"""
        patterns = [
            r'\$\s*([\d,]+(?:\.\d{2})?)',
            r'([\d,]+(?:\.\d{2})?)\s*dollars',
            r'amount:\s*\$?([\d,]+(?:\.\d{2})?)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    return float(match.group(1).replace(',', ''))
                except ValueError:
                    continue
        
        return None
    
    def _extract_requester(self, email_data: Dict[str, Any]) -> str:
        """Extract requester ID (usually the sender)"""
        sender = email_data.get("from", "")
        if sender:
            return self._generate_node_id("person", sender)
        return None
    
    def _extract_approver(self, email_data: Dict[str, Any]) -> str:
        """Extract approver ID (usually the recipient)"""
        recipients = email_data.get("to", [])
        if recipients:
            # Take first recipient as primary approver
            return self._generate_node_id("person", recipients[0])
        return None
    
    def _determine_status(self, text: str) -> str:
        """Determine approval status from text"""
        text_lower = text.lower()
        
        if "approved" in text_lower or "authorized" in text_lower:
            return "approved"
        elif "rejected" in text_lower or "denied" in text_lower:
            return "rejected"
        elif "pending" in text_lower or "review" in text_lower:
            return "pending"
        elif "can you" in text_lower or "please" in text_lower:
            return "requested"
        else:
            return "pending"
    
    def _extract_description(self, text: str) -> str:
        """Extract approval description"""
        # Take first few sentences or first paragraph
        lines = text.split("\n")
        description_lines = []
        
        for line in lines:
            if line.strip():
                description_lines.append(line.strip())
                if len(" ".join(description_lines)) > 200:
                    break
        
        description = " ".join(description_lines)[:300]
        return description if description else "Approval request"
    
    def _generate_approval_id(self, message_id: str) -> str:
        """Generate unique approval ID"""
        approval_hash = hashlib.md5(message_id.encode()).hexdigest()[:8]
        return f"approval_{approval_hash}"
    
    def get_all_approvals(self) -> List[ApprovalRequestNode]:
        """Return all cached approval requests"""
        return list(self.approval_cache.values())
    
    def _process_doc(self, doc, field_name: str) -> List[Any]:
        """Process spaCy doc for approval entities"""
        # Look for modal verbs and approval-related patterns
        return [token for token in doc 
                if token.text.lower() in ["approve", "authorized", "approval"]]