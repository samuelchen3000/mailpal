"""
Node Schema Definitions for NetworkX DAG
Defines all node types with their attributes in a DDL-like structure
"""

from enum import Enum
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from datetime import datetime


class NodeType(str, Enum):
    """Enumeration of all possible node types in the graph"""
    # Core entities
    PERSON = "person"
    ORGANIZATION = "organization"
    EVENT = "event"
    TASK = "task"
    EMAIL = "email"
    DOCUMENT = "document"
    TOPIC = "topic"
    
    # Procurement/Financial entities
    PURCHASE_ORDER = "purchase_order"
    QUOTE = "quote"
    INVOICE = "invoice"
    VENDOR = "vendor"
    SUPPLIER = "supplier"
    CUSTOMER = "customer"
    
    # Approval/Workflow entities
    APPROVAL_REQUEST = "approval_request"
    AUTHORIZATION = "authorization"
    WORKFLOW = "workflow"
    
    # Location entities
    LOCATION = "location"
    FACILITY = "facility"
    WAREHOUSE = "warehouse"
    
    # Product/Inventory entities
    PRODUCT = "product"
    INVENTORY_ITEM = "inventory_item"
    SHIPMENT = "shipment"
    DELIVERY = "delivery"
    
    # Project/Initiative entities
    PROJECT = "project"
    MILESTONE = "milestone"
    INITIATIVE = "initiative"
    
    # Meeting/Schedule entities
    MEETING = "meeting"
    APPOINTMENT = "appointment"
    INTERVIEW = "interview"


class BaseNode(BaseModel):
    """Base class for all nodes with common attributes"""
    node_id: str = Field(..., description="Unique identifier for the node")
    node_type: NodeType = Field(..., description="Type of the node")
    label: str = Field(..., description="Display label for the node")
    created_at: datetime = Field(default_factory=datetime.now)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        use_enum_values = True


class PersonNode(BaseNode):
    """Person entity node"""
    node_type: NodeType = NodeType.PERSON
    email_address: Optional[str] = None
    full_name: str
    role: Optional[str] = None
    organization: Optional[str] = None
    mentions_count: int = 0
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        """Convert to NetworkX node attributes"""
        return {
            "type": self.node_type,
            "label": self.label,
            "email": self.email_address,
            "name": self.full_name,
            "role": self.role,
            "organization": self.organization,
            "mentions_count": self.mentions_count,
            "metadata": self.metadata
        }


class OrganizationNode(BaseNode):
    """Organization entity node"""
    node_type: NodeType = NodeType.ORGANIZATION
    organization_name: str
    industry: Optional[str] = None
    relationship_type: Optional[str] = None
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        return {
            "type": self.node_type,
            "label": self.label,
            "name": self.organization_name,
            "industry": self.industry,
            "relationship_type": self.relationship_type,
            "metadata": self.metadata
        }


class EventNode(BaseNode):
    """Event/Meeting entity node"""
    node_type: NodeType = NodeType.EVENT
    event_name: str
    event_date: Optional[datetime] = None
    location: Optional[str] = None
    participants: List[str] = Field(default_factory=list)
    duration: Optional[int] = None
    status: str = "scheduled"
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        return {
            "type": self.node_type,
            "label": self.label,
            "name": self.event_name,
            "date": self.event_date.isoformat() if self.event_date else None,
            "location": self.location,
            "participants": self.participants,
            "duration": self.duration,
            "status": self.status,
            "metadata": self.metadata
        }


class TaskNode(BaseNode):
    """Task/To-Do entity node"""
    node_type: NodeType = NodeType.TASK
    task_description: str
    assignee: Optional[str] = None
    assigner: Optional[str] = None
    due_date: Optional[datetime] = None
    priority: str = "medium"
    status: str = "open"
    depends_on: List[str] = Field(default_factory=list)
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        return {
            "type": self.node_type,
            "label": self.label,
            "description": self.task_description,
            "assignee": self.assignee,
            "assigner": self.assigner,
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "priority": self.priority,
            "status": self.status,
            "depends_on": self.depends_on,
            "metadata": self.metadata
        }


class EmailNode(BaseNode):
    """Email message node"""
    node_type: NodeType = NodeType.EMAIL
    subject: str
    sender: str
    recipients: List[str] = Field(default_factory=list)
    cc_recipients: List[str] = Field(default_factory=list)
    timestamp: datetime
    thread_id: Optional[str] = None
    in_reply_to: Optional[str] = None
    body_preview: Optional[str] = None
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        return {
            "type": self.node_type,
            "label": self.label,
            "subject": self.subject,
            "sender": self.sender,
            "recipients": self.recipients,
            "cc": self.cc_recipients,
            "timestamp": self.timestamp.isoformat(),
            "thread_id": self.thread_id,
            "in_reply_to": self.in_reply_to,
            "preview": self.body_preview,
            "metadata": self.metadata
        }


class PurchaseOrderNode(BaseNode):
    """Purchase order node"""
    node_type: NodeType = NodeType.PURCHASE_ORDER
    po_number: str
    buyer: str
    vendor: str
    amount: float
    items: List[str] = Field(default_factory=list)
    status: str = "pending"
    created_date: datetime = Field(default_factory=datetime.now)
    delivery_date: Optional[datetime] = None
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        return {
            "type": self.node_type,
            "label": self.label,
            "po_number": self.po_number,
            "buyer": self.buyer,
            "vendor": self.vendor,
            "amount": self.amount,
            "items": self.items,
            "status": self.status,
            "created_date": self.created_date.isoformat(),
            "delivery_date": self.delivery_date.isoformat() if self.delivery_date else None,
            "metadata": self.metadata
        }


class ApprovalRequestNode(BaseNode):
    """Approval request node"""
    node_type: NodeType = NodeType.APPROVAL_REQUEST
    request_type: str
    requester: str
    approver: str
    approval_code: Optional[str] = None
    status: str = "pending"
    amount: Optional[float] = None
    description: str = ""
    requested_date: datetime = Field(default_factory=datetime.now)
    approved_date: Optional[datetime] = None
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        return {
            "type": self.node_type,
            "label": self.label,
            "request_type": self.request_type,
            "requester": self.requester,
            "approver": self.approver,
            "approval_code": self.approval_code,
            "status": self.status,
            "amount": self.amount,
            "description": self.description,
            "requested_date": self.requested_date.isoformat(),
            "approved_date": self.approved_date.isoformat() if self.approved_date else None,
            "metadata": self.metadata
        }


class VendorNode(BaseNode):
    """Vendor/Supplier node"""
    node_type: NodeType = NodeType.VENDOR
    vendor_name: str
    contact_person: Optional[str] = None
    contact_email: Optional[str] = None
    products_services: List[str] = Field(default_factory=list)
    relationship_status: str = "active"
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        return {
            "type": self.node_type,
            "label": self.label,
            "name": self.vendor_name,
            "contact_person": self.contact_person,
            "contact_email": self.contact_email,
            "products_services": self.products_services,
            "relationship_status": self.relationship_status,
            "metadata": self.metadata
        }


class LocationNode(BaseNode):
    """Location/Facility node"""
    node_type: NodeType = NodeType.LOCATION
    location_name: str
    address: Optional[str] = None
    location_type: Optional[str] = None
    capacity: Optional[int] = None
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        return {
            "type": self.node_type,
            "label": self.label,
            "name": self.location_name,
            "address": self.address,
            "location_type": self.location_type,
            "capacity": self.capacity,
            "metadata": self.metadata
        }


class DeliveryNode(BaseNode):
    """Delivery/Shipment node"""
    node_type: NodeType = NodeType.DELIVERY
    delivery_id: str
    origin: str
    destination: str
    scheduled_date: datetime
    actual_date: Optional[datetime] = None
    status: str = "scheduled"
    carrier: Optional[str] = None
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        return {
            "type": self.node_type,
            "label": self.label,
            "delivery_id": self.delivery_id,
            "origin": self.origin,
            "destination": self.destination,
            "scheduled_date": self.scheduled_date.isoformat(),
            "actual_date": self.actual_date.isoformat() if self.actual_date else None,
            "status": self.status,
            "carrier": self.carrier,
            "metadata": self.metadata
        }


class MeetingNode(BaseNode):
    """Meeting node"""
    node_type: NodeType = NodeType.MEETING
    meeting_title: str
    organizer: str
    attendees: List[str] = Field(default_factory=list)
    scheduled_time: datetime
    duration: Optional[int] = None
    location: Optional[str] = None
    meeting_type: str = "general"
    status: str = "scheduled"
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        return {
            "type": self.node_type,
            "label": self.label,
            "title": self.meeting_title,
            "organizer": self.organizer,
            "attendees": self.attendees,
            "scheduled_time": self.scheduled_time.isoformat(),
            "duration": self.duration,
            "location": self.location,
            "meeting_type": self.meeting_type,
            "status": self.status,
            "metadata": self.metadata
        }


class TopicNode(BaseNode):
    """Topic/Subject matter node"""
    node_type: NodeType = NodeType.TOPIC
    topic_name: str
    keywords: List[str] = Field(default_factory=list)
    relevance_score: float = 0.0
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        return {
            "type": self.node_type,
            "label": self.topic_name,
            "keywords": self.keywords,
            "relevance_score": self.relevance_score,
            "metadata": self.metadata
        }


# Node type mapping for dynamic instantiation
NODE_TYPE_MAPPING = {
    NodeType.PERSON: PersonNode,
    NodeType.ORGANIZATION: OrganizationNode,
    NodeType.EVENT: EventNode,
    NodeType.TASK: TaskNode,
    NodeType.EMAIL: EmailNode,
    NodeType.TOPIC: TopicNode,
    NodeType.PURCHASE_ORDER: PurchaseOrderNode,
    NodeType.APPROVAL_REQUEST: ApprovalRequestNode,
    NodeType.VENDOR: VendorNode,
    NodeType.LOCATION: LocationNode,
    NodeType.DELIVERY: DeliveryNode,
    NodeType.MEETING: MeetingNode,
}


def create_node(node_type: NodeType, **kwargs) -> BaseNode:
    """Factory function to create nodes of appropriate type"""
    node_class = NODE_TYPE_MAPPING.get(node_type)
    if not node_class:
        raise ValueError(f"Unknown node type: {node_type}")
    return node_class(**kwargs)