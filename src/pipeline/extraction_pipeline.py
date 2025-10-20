"""
Entity Extraction Pipeline
Orchestrates all extractors and relationship builders
"""

from typing import List, Dict, Any, Tuple
import json
from pathlib import Path

from src.nlp.spacy_processor import SpacyProcessor
from src.nlp.pattern_matcher import PatternMatcher
from src.extractors.person_extractor import PersonExtractor
from src.extractors.task_extractor import TaskExtractor
from src.extractors.approval_extractor import ApprovalExtractor
from src.extractors.procurement_extractor import ProcurementExtractor
from src.extractors.scheduling_extractor import SchedulingExtractor
from src.relationships.communication_edges import CommunicationEdgeBuilder
from src.relationships.assignment_edges import AssignmentEdgeBuilder
from src.relationships.approval_edges import ApprovalEdgeBuilder
from src.relationships.procurement_edges import ProcurementEdgeBuilder
from src.relationships.scheduling_edges import SchedulingEdgeBuilder
from src.relationships.coordination_edges import CoordinationEdgeBuilder
from src.schemas.node_schema import BaseNode
from src.schemas.edge_schema import BaseEdge


class ExtractionPipeline:
    """
    Main pipeline that orchestrates entity extraction and relationship building
    Designed to be modular and extensible
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize pipeline with configuration
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        
        # Initialize NLP processors
        self.nlp_processor = SpacyProcessor(
            model_name=self.config.get("spacy_model", "en_core_web_sm")
        )
        self.pattern_matcher = PatternMatcher()
        
        # Initialize extractors
        self.person_extractor = PersonExtractor(
            nlp_processor=self.nlp_processor,
            pattern_matcher=self.pattern_matcher
        )
        self.task_extractor = TaskExtractor(
            nlp_processor=self.nlp_processor,
            pattern_matcher=self.pattern_matcher
        )
        self.approval_extractor = ApprovalExtractor(
            nlp_processor=self.nlp_processor,
            pattern_matcher=self.pattern_matcher
        )
        self.procurement_extractor = ProcurementExtractor(
            nlp_processor=self.nlp_processor,
            pattern_matcher=self.pattern_matcher
        )
        self.scheduling_extractor = SchedulingExtractor(
            nlp_processor=self.nlp_processor,
            pattern_matcher=self.pattern_matcher
        )
        
        # Initialize relationship builders
        self.communication_builder = CommunicationEdgeBuilder()
        self.assignment_builder = AssignmentEdgeBuilder()
        self.approval_builder = ApprovalEdgeBuilder()
        self.procurement_builder = ProcurementEdgeBuilder()
        self.scheduling_builder = SchedulingEdgeBuilder()
        self.coordination_builder = CoordinationEdgeBuilder()
        
        # Storage for extracted entities
        self.nodes = []
        self.edges = []
    
    def process_emails(self, email_data: List[Dict[str, Any]]) -> Tuple[List[BaseNode], List[BaseEdge]]:
        """
        Main processing method - extracts all entities and relationships
        
        Args:
            email_data: List of email dictionaries
            
        Returns:
            Tuple of (nodes, edges)
        """
        print(f"Processing {len(email_data)} emails...")
        
        # Step 1: Extract entities
        print("Extracting entities...")
        self._extract_all_entities(email_data)
        
        # Step 2: Build relationships
        print("Building relationships...")
        self._build_all_relationships(email_data)
        
        print(f"Extraction complete: {len(self.nodes)} nodes, {len(self.edges)} edges")
        
        return self.nodes, self.edges
    
    def _extract_all_entities(self, email_data: List[Dict[str, Any]]):
        """Extract all entity types from emails"""
        
        # Extract persons
        for email in email_data:
            persons = self.person_extractor.extract(email)
            # Persons are cached in extractor, no need to add duplicates
        
        # Get all unique persons
        all_persons = self.person_extractor.get_all_persons()
        self.nodes.extend(all_persons)
        print(f"  - Extracted {len(all_persons)} unique persons")
        
        # Extract tasks
        for email in email_data:
            tasks = self.task_extractor.extract(email)
            # Tasks are cached in extractor
        
        # Get all unique tasks
        all_tasks = self.task_extractor.get_all_tasks()
        self.nodes.extend(all_tasks)
        print(f"  - Extracted {len(all_tasks)} tasks")
        
        # Extract approval requests
        for email in email_data:
            approvals = self.approval_extractor.extract(email)
            # Approvals are cached in extractor
        
        all_approvals = self.approval_extractor.get_all_approvals()
        self.nodes.extend(all_approvals)
        print(f"  - Extracted {len(all_approvals)} approval requests")
        
        # Extract procurement entities (purchase orders and vendors)
        for email in email_data:
            orders = self.procurement_extractor.extract(email)
            # Orders and vendors are cached in extractor
        
        all_orders = self.procurement_extractor.get_all_orders()
        all_vendors = self.procurement_extractor.get_all_vendors()
        self.nodes.extend(all_orders)
        self.nodes.extend(all_vendors)
        print(f"  - Extracted {len(all_orders)} purchase orders")
        print(f"  - Extracted {len(all_vendors)} vendors")
        
        # Extract scheduling entities (events, meetings, deliveries)
        for email in email_data:
            events = self.scheduling_extractor.extract(email)
            # Events are cached in extractor
        
        all_events = self.scheduling_extractor.get_all_events()
        self.nodes.extend(all_events)
        print(f"  - Extracted {len(all_events)} scheduled events")
    
    def _build_all_relationships(self, email_data: List[Dict[str, Any]]):
        """Build all relationship edges"""
        
        # Build communication edges
        comm_edges = self.communication_builder.build_edges_from_email_batch(email_data)
        self.edges.extend(comm_edges)
        print(f"  - Built {len(comm_edges)} communication edges")
        
        # Build assignment edges
        all_tasks = self.task_extractor.get_all_tasks()
        assignment_edges = self.assignment_builder.build_edges_for_tasks(all_tasks)
        self.edges.extend(assignment_edges)
        print(f"  - Built {len(assignment_edges)} assignment edges")
        
        # Build approval edges
        approval_edges = []
        for email in email_data:
            edges = self.approval_builder.build_edges_from_email(email)
            approval_edges.extend(edges)
        self.edges.extend(approval_edges)
        print(f"  - Built {len(approval_edges)} approval edges")
        
        # Build procurement edges
        procurement_edges = []
        for email in email_data:
            edges = self.procurement_builder.build_edges_from_email(email)
            procurement_edges.extend(edges)
        self.edges.extend(procurement_edges)
        print(f"  - Built {len(procurement_edges)} procurement edges")
        
        # Build scheduling edges
        scheduling_edges = []
        for email in email_data:
            edges = self.scheduling_builder.build_edges_from_email(email)
            scheduling_edges.extend(edges)
        self.edges.extend(scheduling_edges)
        print(f"  - Built {len(scheduling_edges)} scheduling edges")
        
        # Build coordination edges
        coordination_edges = []
        for email in email_data:
            edges = self.coordination_builder.build_edges_from_email(email)
            coordination_edges.extend(edges)
        self.edges.extend(coordination_edges)
        print(f"  - Built {len(coordination_edges)} coordination edges")
        
        # Update communication edge weights based on frequency
        self.communication_builder.update_edge_weights()
    
    def export_to_json(self, output_dir: str = "data/processed"):
        """
        Export extracted entities and relationships to JSON
        
        Args:
            output_dir: Directory to save output files
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Export nodes
        nodes_data = {
            "nodes": [
                {
                    "id": node.node_id,
                    "type": node.node_type,
                    "attributes": node.to_networkx_attrs()
                }
                for node in self.nodes
            ],
            "count": len(self.nodes)
        }
        
        with open(output_path / "nodes.json", "w") as f:
            json.dump(nodes_data, f, indent=2, default=str)
        
        # Export edges
        edges_data = {
            "edges": [
                {
                    "source": edge.source,
                    "target": edge.target,
                    "type": edge.edge_type,
                    "attributes": edge.to_networkx_attrs()
                }
                for edge in self.edges
            ],
            "count": len(self.edges)
        }
        
        with open(output_path / "edges.json", "w") as f:
            json.dump(edges_data, f, indent=2, default=str)
        
        print(f"\nExported to {output_dir}/")
        print(f"  - nodes.json ({len(self.nodes)} nodes)")
        print(f"  - edges.json ({len(self.edges)} edges)")
    
    def get_extraction_summary(self) -> Dict[str, Any]:
        """Get summary statistics of extraction"""
        
        # Count nodes by type
        node_counts = {}
        for node in self.nodes:
            node_type = node.node_type
            node_counts[node_type] = node_counts.get(node_type, 0) + 1
        
        # Count edges by type
        edge_counts = {}
        for edge in self.edges:
            edge_type = edge.edge_type
            edge_counts[edge_type] = edge_counts.get(edge_type, 0) + 1
        
        return {
            "total_nodes": len(self.nodes),
            "total_edges": len(self.edges),
            "nodes_by_type": node_counts,
            "edges_by_type": edge_counts
        }
    
    def clear_all(self):
        """Clear all cached data"""
        self.nodes = []
        self.edges = []
        self.person_extractor.clear_cache()
        self.task_extractor.clear_cache()
        self.approval_extractor.clear_cache()
        self.procurement_extractor.clear_cache()
        self.scheduling_extractor.clear_cache()
        self.communication_builder.clear_edges()
        self.assignment_builder.clear_edges()
        self.approval_builder.clear_edges()
        self.procurement_builder.clear_edges()
        self.scheduling_builder.clear_edges()
        self.coordination_builder.clear_edges()
    
    def get_nodes(self) -> List[BaseNode]:
        """Return all extracted nodes"""
        return self.nodes
    
    def get_edges(self) -> List[BaseEdge]:
        """Return all extracted edges"""
        return self.edges