"""
Procurement Entity Extractor
Extracts purchase orders, quotes, vendor relationships from email content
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
from schemas.node_schema import PurchaseOrderNode, VendorNode, NodeType


class ProcurementExtractor(BaseExtractor):
    """
    Extracts procurement-related entities using:
    1. Pattern matching for orders, amounts, items
    2. NLP for entity recognition
    3. Financial data extraction
    """
    
    def __init__(self, nlp_processor=None, pattern_matcher=None):
        super().__init__(nlp_processor, pattern_matcher)
        self.order_cache = {}
        self.vendor_cache = {}
    
    def get_node_type(self) -> str:
        return NodeType.PURCHASE_ORDER
    
    def extract(self, email_data: Dict[str, Any]) -> List[PurchaseOrderNode]:
        """
        Extract procurement entities from email
        
        Args:
            email_data: Dict with keys: from, to, subject, body, date, message_id
            
        Returns:
            List of PurchaseOrderNode objects
        """
        orders = []
        subject = email_data.get("subject", "")
        body_text = email_data.get("body", "")
        
        if not body_text and not subject:
            return orders
        
        full_text = f"{subject}\n{body_text}"
        
        # Extract using pattern matcher
        if self.pattern_matcher:
            orders.extend(self._extract_with_patterns(full_text, email_data))
        
        # Extract using NLP
        if self.nlp_processor:
            orders.extend(self._extract_with_nlp(full_text, email_data))
        
        return orders
    
    def _extract_with_patterns(self, text: str, email_data: Dict[str, Any]) -> List[PurchaseOrderNode]:
        """Extract purchase orders using pattern matching"""
        orders = []
        
        pattern_results = self.pattern_matcher.extract_all_patterns(text)
        
        # Check if this is a procurement-related email
        if not self._is_procurement_email(text):
            return orders
        
        # Extract financial data
        amounts = self._extract_amounts(text)
        items = self._extract_items(text)
        
        # Determine buyer and vendor
        buyer_id = self._extract_buyer(email_data)
        vendor_id = self._extract_vendor(email_data, text)
        
        if buyer_id and (amounts or items):
            order_node = self._create_purchase_order_node(
                buyer_id=buyer_id,
                vendor_id=vendor_id,
                amounts=amounts,
                items=items,
                email_data=email_data
            )
            if order_node:
                orders.append(order_node)
        
        return orders
    
    def _extract_with_nlp(self, text: str, email_data: Dict[str, Any]) -> List[PurchaseOrderNode]:
        """Extract purchase orders using NLP"""
        orders = []
        
        if not self._is_procurement_email(text):
            return orders
        
        doc = self.nlp_processor.process_text(text)
        
        # Extract monetary entities
        money_entities = [ent for ent in doc.ents if ent.label_ == "MONEY"]
        
        # Extract organization entities (potential vendors)
        org_entities = [ent for ent in doc.ents if ent.label_ == "ORG"]
        
        if money_entities:
            buyer_id = self._extract_buyer(email_data)
            vendor_id = self._extract_vendor(email_data, text)
            
            amounts = [self._parse_money_entity(ent.text) for ent in money_entities]
            amounts = [a for a in amounts if a is not None]
            
            if buyer_id and amounts:
                order_node = self._create_purchase_order_node(
                    buyer_id=buyer_id,
                    vendor_id=vendor_id,
                    amounts=amounts,
                    items=[],
                    email_data=email_data
                )
                if order_node:
                    orders.append(order_node)
        
        return orders
    
    def _create_purchase_order_node(
        self,
        buyer_id: str,
        vendor_id: str,
        amounts: List[float],
        items: List[str],
        email_data: Dict[str, Any]
    ) -> Optional[PurchaseOrderNode]:
        """Create a PurchaseOrderNode"""
        
        po_id = self._generate_po_id(email_data.get("message_id"))
        
        if po_id in self.order_cache:
            return None
        
        # Get total amount
        total_amount = max(amounts) if amounts else 0.0
        
        # Determine status based on email content
        status = self._determine_order_status(email_data.get("body", ""))
        
        # Generate PO number
        po_number = f"PO-{datetime.now().strftime('%Y%m')}-{po_id[-6:]}"
        
        order_node = PurchaseOrderNode(
            node_id=po_id,
            label=f"Purchase Order {po_number}",
            po_number=po_number,
            buyer=buyer_id,
            vendor=vendor_id,
            amount=total_amount,
            items=items,
            status=status,
            created_date=email_data.get("date", datetime.now()),
            metadata={
                "message_id": email_data.get("message_id"),
                "extracted_from": "email",
                "all_amounts": amounts
            }
        )
        
        self.order_cache[po_id] = order_node
        return order_node
    
    def extract_vendors(self, email_data: Dict[str, Any]) -> List[VendorNode]:
        """Extract vendor entities from email"""
        vendors = []
        
        body_text = email_data.get("body", "")
        subject = email_data.get("subject", "")
        full_text = f"{subject}\n{body_text}"
        
        if not self._is_procurement_email(full_text):
            return vendors
        
        # Extract vendor from email domain
        vendor_email = None
        sender = email_data.get("from", "")
        recipients = email_data.get("to", [])
        
        # Check if sender is external (potential vendor)
        if self._is_external_email(sender):
            vendor_email = sender
        else:
            # Check recipients for external emails
            for recipient in recipients:
                if self._is_external_email(recipient):
                    vendor_email = recipient
                    break
        
        if vendor_email:
            vendor_node = self._create_vendor_node(vendor_email, full_text)
            if vendor_node:
                vendors.append(vendor_node)
        
        return vendors
    
    def _create_vendor_node(self, email: str, context_text: str) -> Optional[VendorNode]:
        """Create a VendorNode"""
        
        vendor_id = self._generate_node_id("vendor", email)
        
        if vendor_id in self.vendor_cache:
            return None
        
        # Extract vendor name from email
        vendor_name = self._extract_vendor_name_from_email(email)
        
        # Extract products/services mentioned
        products = self._extract_mentioned_products(context_text)
        
        vendor_node = VendorNode(
            node_id=vendor_id,
            label=vendor_name,
            vendor_name=vendor_name,
            contact_email=email,
            products_services=products,
            relationship_status="active",
            metadata={
                "extracted_from": "email"
            }
        )
        
        self.vendor_cache[vendor_id] = vendor_node
        return vendor_node
    
    def _is_procurement_email(self, text: str) -> bool:
        """Check if email is procurement-related"""
        keywords = [
            "order", "purchase", "quote", "pricing", "price",
            "supplier", "vendor", "invoice", "buy", "cost"
        ]
        text_lower = text.lower()
        return any(kw in text_lower for kw in keywords)
    
    def _extract_amounts(self, text: str) -> List[float]:
        """Extract monetary amounts from text"""
        amounts = []
        
        # Pattern for currency amounts
        patterns = [
            r'\$\s*([\d,]+(?:\.\d{2})?)',  # $1,000.00
            r'([\d,]+(?:\.\d{2})?)\s*(?:dollars|USD)',  # 1000 dollars
            r'Total:\s*\$?([\d,]+(?:\.\d{2})?)'  # Total: $1000
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    amount = float(match.replace(',', ''))
                    amounts.append(amount)
                except ValueError:
                    continue
        
        return amounts
    
    def _extract_items(self, text: str) -> List[str]:
        """Extract list of items from text"""
        items = []
        
        # Look for bulleted lists
        bullet_pattern = r'[-•]\s*([^\n]+)'
        matches = re.findall(bullet_pattern, text)
        
        if matches:
            items = [m.strip() for m in matches if len(m.strip()) > 3]
        
        return items[:20]  # Limit to 20 items
    
    def _extract_buyer(self, email_data: Dict[str, Any]) -> str:
        """Extract buyer ID from email sender"""
        sender = email_data.get("from", "")
        if sender:
            return self._generate_node_id("person", sender)
        return None
    
    def _extract_vendor(self, email_data: Dict[str, Any], text: str) -> str:
        """Extract vendor ID"""
        # Check recipients for external emails
        recipients = email_data.get("to", [])
        for recipient in recipients:
            if self._is_external_email(recipient):
                return self._generate_node_id("vendor", recipient)
        
        # Fall back to extracting from text
        return "vendor_unknown"
    
    def _is_external_email(self, email: str) -> bool:
        """Check if email is from external domain"""
        # Simple heuristic: check if domain is different from known internal domains
        # In production, maintain a list of internal domains
        internal_domains = ["sweethavenbakery.com", "company.com"]
        
        if "@" in email:
            domain = email.split("@")[-1].lower()
            domain = domain.split(">")[0] if ">" in domain else domain
            return not any(internal in domain for internal in internal_domains)
        
        return False
    
    def _extract_vendor_name_from_email(self, email: str) -> str:
        """Extract vendor name from email domain"""
        if "@" in email:
            domain = email.split("@")[-1]
            domain = domain.split(">")[0] if ">" in domain else domain
            # Remove TLD
            name = domain.split(".")[0]
            return name.replace("-", " ").title()
        return "Unknown Vendor"
    
    def _extract_mentioned_products(self, text: str) -> List[str]:
        """Extract product/service mentions"""
        # Simple keyword extraction
        product_keywords = ["flour", "sugar", "chocolate", "supplies", "equipment"]
        mentioned = []
        
        text_lower = text.lower()
        for keyword in product_keywords:
            if keyword in text_lower:
                mentioned.append(keyword)
        
        return mentioned
    
    def _determine_order_status(self, text: str) -> str:
        """Determine order status from email content"""
        text_lower = text.lower()
        
        if "confirmed" in text_lower or "approved" in text_lower:
            return "confirmed"
        elif "pending" in text_lower or "review" in text_lower:
            return "pending"
        elif "cancelled" in text_lower:
            return "cancelled"
        else:
            return "requested"
    
    def _parse_money_entity(self, text: str) -> Optional[float]:
        """Parse NLP-extracted money entity"""
        try:
            # Remove currency symbols and parse
            cleaned = re.sub(r'[^\d.]', '', text)
            return float(cleaned)
        except ValueError:
            return None
    
    def _generate_po_id(self, message_id: str) -> str:
        """Generate unique PO ID"""
        po_hash = hashlib.md5(message_id.encode()).hexdigest()[:8]
        return f"po_{po_hash}"
    
    def get_all_orders(self) -> List[PurchaseOrderNode]:
        """Return all cached orders"""
        return list(self.order_cache.values())
    
    def get_all_vendors(self) -> List[VendorNode]:
        """Return all cached vendors"""
        return list(self.vendor_cache.values())
    
    def _process_doc(self, doc, field_name: str) -> List[Any]:
        """Process spaCy doc for procurement entities"""
        return [ent for ent in doc.ents if ent.label_ in ["MONEY", "ORG", "PRODUCT"]]