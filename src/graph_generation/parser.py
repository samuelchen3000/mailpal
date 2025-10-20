"""
parser.py - Parse nodes.json and edges.json files
"""
import json
from typing import Dict, List, Any
from collections import defaultdict


class GraphDataParser:
    """Parse and validate graph data from JSON files"""
    
    def __init__(self, nodes_file: str, edges_file: str):
        self.nodes_file = nodes_file
        self.edges_file = edges_file
        self.nodes_data = None
        self.edges_data = None
        self.node_types = defaultdict(list)
        self.edge_types = defaultdict(list)
    
    def load_json(self, filepath: str) -> Dict:
        """Load JSON data from file"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"Could not find file: {filepath}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in {filepath}: {e}")
    
    def parse(self) -> Dict[str, Any]:
        """
        Parse both nodes and edges files
        
        Returns:
            Dict with categorized nodes and edges
        """
        print("📂 Loading graph data...")
        
        # Load raw data
        self.nodes_data = self.load_json(self.nodes_file)
        self.edges_data = self.load_json(self.edges_file)
        
        # Categorize nodes by type
        for node in self.nodes_data.get('nodes', []):
            node_type = node.get('type', 'unknown')
            self.node_types[node_type].append(node)
        
        # Categorize edges by type
        for edge in self.edges_data.get('edges', []):
            edge_type = edge.get('type', 'unknown')
            self.edge_types[edge_type].append(edge)
        
        print(f"✅ Loaded {len(self.nodes_data.get('nodes', []))} nodes")
        print(f"✅ Loaded {len(self.edges_data.get('edges', []))} edges")
        print(f"📊 Node types: {list(self.node_types.keys())}")
        print(f"📊 Edge types: {list(self.edge_types.keys())}")
        
        return {
            'nodes': self.nodes_data.get('nodes', []),
            'edges': self.edges_data.get('edges', []),
            'node_types': dict(self.node_types),
            'edge_types': dict(self.edge_types)
        }
    
    def get_all_people(self) -> List[Dict]:
        """Get all person nodes"""
        return self.node_types.get('person', [])
    
    def get_all_tasks(self) -> List[Dict]:
        """Get all task nodes"""
        return self.node_types.get('task', [])
    
    def validate(self) -> bool:
        """Basic validation of data structure"""
        if not self.nodes_data or not self.edges_data:
            return False
        
        # Check for required fields
        if 'nodes' not in self.nodes_data or 'edges' not in self.edges_data:
            return False
        
        return True