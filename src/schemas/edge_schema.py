"""
Edge Schema Definitions for Directional NetworkX DAG
Defines all edge/relationship types with directionality
"""

from enum import Enum
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class EdgeType(str, Enum):
    """Enumeration of all possible directed edge types"""
    # Communication edges
    SENDS_EMAIL = "sends_email"
    RECEIVES_EMAIL = "receives_email"
    CC_ON_EMAIL = "cc_on_email"
    REPLIES_TO = "replies_to"
    
    # Task/Work edges
    ASSIGNS_TASK = "assigns_task"
    ASSIGNED_TO = "assigned_to"
    COMPLETES_TASK = "completes_task"
    DEPENDS_ON = "depends_on"
    BLOCKS = "blocks"
    
    # Event/Scheduling edges
    ORGANIZES_EVENT = "organizes_event"
    ATTENDS_EVENT = "attends_event"
    SCHEDULES_EVENT = "schedules_event"
    SCHEDULES_WITH = "schedules_with"
    SCHEDULES_MEETING = "schedules_meeting"
    COORDINATES_EVENT = "coordinates_event"
    CONFIRMS_ATTENDANCE = "confirms_attendance"
    
    # Procurement/Purchase edges
    REQUESTS_QUOTE = "requests_quote"
    PROVIDES_QUOTE = "provides_quote"
    PLACES_ORDER = "places_order"
    APPROVES_ORDER = "approves_order"
    CONFIRMS_ORDER = "confirms_order"
    NEGOTIATES_WITH = "negotiates_with"
    PURCHASES_FROM = "purchases_from"
    SELLS_TO = "sells_to"
    
    # Approval/Authorization edges
    REQUESTS_APPROVAL = "requests_approval"
    APPROVES = "approves"
    REJECTS = "rejects"
    AUTHORIZES = "authorizes"
    PROCESSES = "processes"
    NOTIFIES_APPROVAL = "notifies_approval"
    CONFIRMS = "confirms"
    SIGNS_OFF = "signs_off"
    
    # Coordination/Delegation edges
    COORDINATES_WITH = "coordinates_with"
    DELEGATES_TO = "delegates_to"
    COORDINATES_ACTIVITY = "coordinates_activity"
    COLLABORATES_WITH = "collaborates_with"
    REQUESTS_CONFIRMATION = "requests_confirmation"
    UPDATES = "updates"
    FOLLOWS_UP = "follows_up"
    SYNCS_WITH = "syncs_with"
    
    # Reporting/Information edges
    REPORTS_STATUS_TO = "reports_status_to"
    ESCALATES_TO = "escalates_to"
    INFORMS = "informs"
    NOTIFIES = "notifies"
    SHARES_WITH = "shares_with"
    
    # Association edges
    WORKS_FOR = "works_for"
    MENTIONS = "mentions"
    REFERENCES = "references"
    RELATED_TO = "related_to"
    
    # Hierarchical edges
    REPORTS_TO = "reports_to"
    MANAGES = "manages"
    SUPERVISES = "supervises"
    
    # Temporal edges
    FOLLOWS = "follows"
    TRIGGERS = "triggers"


class BaseEdge(BaseModel):
    """Base class for all edges with common attributes"""
    source: str = Field(..., description="Source node ID")
    target: str = Field(..., description="Target node ID")
    edge_type: EdgeType = Field(..., description="Type of the directed edge")
    weight: float = Field(default=1.0, description="Edge weight/strength")
    timestamp: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        use_enum_values = True
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        """Convert to NetworkX edge attributes"""
        attrs = {
            "type": self.edge_type,
            "weight": self.weight,
            "metadata": self.metadata
        }
        if self.timestamp:
            attrs["timestamp"] = self.timestamp.isoformat()
        return attrs


class CommunicationEdge(BaseEdge):
    """Edge representing email communication"""
    email_id: Optional[str] = None
    subject: Optional[str] = None
    thread_id: Optional[str] = None
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        attrs = super().to_networkx_attrs()
        attrs.update({
            "email_id": self.email_id,
            "subject": self.subject,
            "thread_id": self.thread_id
        })
        return attrs


class TaskEdge(BaseEdge):
    """Edge representing task-related relationships"""
    task_id: Optional[str] = None
    priority: str = "medium"
    status: Optional[str] = None
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        attrs = super().to_networkx_attrs()
        attrs.update({
            "task_id": self.task_id,
            "priority": self.priority,
            "status": self.status
        })
        return attrs


class EventEdge(BaseEdge):
    """Edge representing event participation and scheduling"""
    event_id: Optional[str] = None
    role: Optional[str] = None
    response_status: str = "pending"
    scheduled_time: Optional[datetime] = None
    location: Optional[str] = None
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        attrs = super().to_networkx_attrs()
        attrs.update({
            "event_id": self.event_id,
            "role": self.role,
            "response_status": self.response_status,
            "scheduled_time": self.scheduled_time.isoformat() if self.scheduled_time else None,
            "location": self.location
        })
        return attrs


class ProcurementEdge(BaseEdge):
    """Edge representing procurement and purchasing relationships"""
    order_id: Optional[str] = None
    amount: Optional[float] = None
    items: list = Field(default_factory=list)
    status: Optional[str] = None
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        attrs = super().to_networkx_attrs()
        attrs.update({
            "order_id": self.order_id,
            "amount": self.amount,
            "items": self.items,
            "status": self.status
        })
        return attrs


class ApprovalEdge(BaseEdge):
    """Edge representing approval workflows"""
    approval_id: Optional[str] = None
    approval_code: Optional[str] = None
    status: Optional[str] = None
    approval_category: Optional[str] = None
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        attrs = super().to_networkx_attrs()
        attrs.update({
            "approval_id": self.approval_id,
            "approval_code": self.approval_code,
            "status": self.status,
            "approval_category": self.approval_category
        })
        return attrs


class CoordinationEdge(BaseEdge):
    """Edge representing coordination and delegation"""
    activity_id: Optional[str] = None
    activity_type: Optional[str] = None
    context: Optional[str] = None
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        attrs = super().to_networkx_attrs()
        attrs.update({
            "activity_id": self.activity_id,
            "activity_type": self.activity_type,
            "context": self.context
        })
        return attrs


class AssociationEdge(BaseEdge):
    """Edge representing general associations"""
    association_strength: float = 1.0
    context: Optional[str] = None
    
    def to_networkx_attrs(self) -> Dict[str, Any]:
        attrs = super().to_networkx_attrs()
        attrs.update({
            "association_strength": self.association_strength,
            "context": self.context
        })
        return attrs


# Edge type mapping for dynamic instantiation
EDGE_TYPE_MAPPING = {
    # Communication
    EdgeType.SENDS_EMAIL: CommunicationEdge,
    EdgeType.RECEIVES_EMAIL: CommunicationEdge,
    EdgeType.CC_ON_EMAIL: CommunicationEdge,
    EdgeType.REPLIES_TO: CommunicationEdge,
    
    # Tasks
    EdgeType.ASSIGNS_TASK: TaskEdge,
    EdgeType.ASSIGNED_TO: TaskEdge,
    EdgeType.COMPLETES_TASK: TaskEdge,
    EdgeType.DEPENDS_ON: TaskEdge,
    EdgeType.BLOCKS: TaskEdge,
    
    # Events/Scheduling
    EdgeType.ORGANIZES_EVENT: EventEdge,
    EdgeType.ATTENDS_EVENT: EventEdge,
    EdgeType.SCHEDULES_EVENT: EventEdge,
    EdgeType.SCHEDULES_WITH: EventEdge,
    EdgeType.SCHEDULES_MEETING: EventEdge,
    EdgeType.COORDINATES_EVENT: EventEdge,
    EdgeType.CONFIRMS_ATTENDANCE: EventEdge,
    
    # Procurement
    EdgeType.REQUESTS_QUOTE: ProcurementEdge,
    EdgeType.PROVIDES_QUOTE: ProcurementEdge,
    EdgeType.PLACES_ORDER: ProcurementEdge,
    EdgeType.APPROVES_ORDER: ProcurementEdge,
    EdgeType.CONFIRMS_ORDER: ProcurementEdge,
    EdgeType.NEGOTIATES_WITH: ProcurementEdge,
    EdgeType.PURCHASES_FROM: ProcurementEdge,
    EdgeType.SELLS_TO: ProcurementEdge,
    
    # Approval
    EdgeType.REQUESTS_APPROVAL: ApprovalEdge,
    EdgeType.APPROVES: ApprovalEdge,
    EdgeType.REJECTS: ApprovalEdge,
    EdgeType.AUTHORIZES: ApprovalEdge,
    EdgeType.PROCESSES: ApprovalEdge,
    EdgeType.NOTIFIES_APPROVAL: ApprovalEdge,
    EdgeType.CONFIRMS: ApprovalEdge,
    EdgeType.SIGNS_OFF: ApprovalEdge,
    
    # Coordination
    EdgeType.COORDINATES_WITH: CoordinationEdge,
    EdgeType.DELEGATES_TO: CoordinationEdge,
    EdgeType.COORDINATES_ACTIVITY: CoordinationEdge,
    EdgeType.COLLABORATES_WITH: CoordinationEdge,
    EdgeType.REQUESTS_CONFIRMATION: CoordinationEdge,
    EdgeType.UPDATES: CoordinationEdge,
    EdgeType.FOLLOWS_UP: CoordinationEdge,
    EdgeType.SYNCS_WITH: CoordinationEdge,
    
    # Reporting
    EdgeType.REPORTS_STATUS_TO: CommunicationEdge,
    EdgeType.ESCALATES_TO: CommunicationEdge,
    EdgeType.INFORMS: CommunicationEdge,
    EdgeType.NOTIFIES: CommunicationEdge,
    EdgeType.SHARES_WITH: CommunicationEdge,
    
    # Association
    EdgeType.WORKS_FOR: AssociationEdge,
    EdgeType.MENTIONS: AssociationEdge,
    EdgeType.REFERENCES: AssociationEdge,
    EdgeType.RELATED_TO: AssociationEdge,
    EdgeType.REPORTS_TO: AssociationEdge,
    EdgeType.MANAGES: AssociationEdge,
    EdgeType.SUPERVISES: AssociationEdge,
    EdgeType.FOLLOWS: AssociationEdge,
    EdgeType.TRIGGERS: AssociationEdge,
}


def create_edge(edge_type: EdgeType, source: str, target: str, **kwargs) -> BaseEdge:
    """Factory function to create edges of appropriate type"""
    edge_class = EDGE_TYPE_MAPPING.get(edge_type, BaseEdge)
    return edge_class(source=source, target=target, edge_type=edge_type, **kwargs)