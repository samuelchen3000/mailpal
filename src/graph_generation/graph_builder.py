"""
graph_builder.py - Build NetworkX graphs from parsed data
"""
import networkx as nx
from typing import Dict, List, Any


class GraphBuilder:
    """Build various graph types from parsed data"""
    
    def __init__(self, parsed_data: Dict[str, Any]):
        self.nodes = parsed_data['nodes']
        self.edges = parsed_data['edges']
        self.node_types = parsed_data['node_types']
        self.edge_types = parsed_data['edge_types']
        self.graphs = {}
    
    def build_communication_graph(self) -> nx.DiGraph:
        """Build person-to-person communication network"""
        G = nx.DiGraph()
        
        # Add person nodes
        for person in self.node_types.get('person', []):
            G.add_node(
                person['id'],
                **person['attributes']
            )
        
        # Add communication edges
        comm_edge_types = ['sends_email', 'receives_email', 'cc_on_email']
        for edge_type in comm_edge_types:
            for edge in self.edge_types.get(edge_type, []):
                source = edge['source']
                target = edge['target']
                
                # Only add if both nodes exist
                if source in G and target in G:
                    weight = edge.get('attributes', {}).get('weight', 1.0)
                    
                    if G.has_edge(source, target):
                        # Increment weight for multiple communications
                        G[source][target]['weight'] += weight
                        G[source][target]['count'] += 1
                    else:
                        G.add_edge(
                            source,
                            target,
                            weight=weight,
                            count=1,
                            edge_type=edge_type,
                            **edge.get('attributes', {})
                        )
        
        return G
    
    def build_task_graph(self) -> nx.DiGraph:
        """Build task dependency network"""
        G = nx.DiGraph()
        
        # Add task nodes
        for task in self.node_types.get('task', []):
            G.add_node(
                task['id'],
                **task['attributes']
            )
        
        # Add person nodes (for assignments)
        for person in self.node_types.get('person', []):
            if person['id'] not in G:
                G.add_node(
                    person['id'],
                    **person['attributes']
                )
        
        # Add assignment edges
        for edge in self.edge_types.get('assigns_task', []):
            if edge['source'] in G and edge['target'] in G:
                G.add_edge(
                    edge['source'],
                    edge['target'],
                    edge_type='assigns_task',
                    **edge.get('attributes', {})
                )
        
        for edge in self.edge_types.get('assigned_to', []):
            if edge['source'] in G and edge['target'] in G:
                G.add_edge(
                    edge['source'],
                    edge['target'],
                    edge_type='assigned_to',
                    **edge.get('attributes', {})
                )
        
        return G
    
    def build_workflow_graph(self) -> nx.DiGraph:
        """Build comprehensive workflow graph"""
        G = nx.DiGraph()
        
        # Add all relevant node types
        node_types_to_include = ['person', 'task', 'approval_request']
        for node_type in node_types_to_include:
            for node in self.node_types.get(node_type, []):
                G.add_node(
                    node['id'],
                    **node['attributes']
                )
        
        # Add workflow-related edges
        workflow_edge_types = [
            'assigns_task', 'assigned_to', 'delegates_to',
            'coordinates_with', 'requests_approval', 'approves',
            'requests_confirmation', 'confirms'
        ]
        
        for edge_type in workflow_edge_types:
            for edge in self.edge_types.get(edge_type, []):
                if edge['source'] in G and edge['target'] in G:
                    G.add_edge(
                        edge['source'],
                        edge['target'],
                        edge_type=edge_type,
                        **edge.get('attributes', {})
                    )
        
        return G
    
    def extract_person_subgraph(self, person_id: str, base_graph: nx.DiGraph = None) -> nx.DiGraph:
        """
        Extract subgraph for a specific person showing their tasks and connections
        
        Args:
            person_id: The person's node ID
            base_graph: Optional base graph to extract from (uses workflow if not provided)
        
        Returns:
            Subgraph containing person and their related tasks/activities
        """
        if base_graph is None:
            base_graph = self.graphs.get('workflow', self.build_workflow_graph())
        
        if person_id not in base_graph:
            print(f"⚠️  Person {person_id} not found in graph")
            return nx.DiGraph()
        
        # Start with person node
        relevant_nodes = {person_id}
        
        # Add all tasks assigned to or by this person
        for node in base_graph.nodes():
            node_data = base_graph.nodes[node]
            
            # Check if it's a task
            if node_data.get('type') == 'task':
                # Check assignments
                assigner = node_data.get('assigner')
                assignee = node_data.get('assignee')
                
                if assigner == person_id or assignee == person_id:
                    relevant_nodes.add(node)
        
        # Add nodes connected via edges
        for edge in base_graph.edges():
            if edge[0] == person_id or edge[1] == person_id:
                relevant_nodes.add(edge[0])
                relevant_nodes.add(edge[1])
        
        # Create subgraph
        subgraph = base_graph.subgraph(relevant_nodes).copy()
        
        return subgraph
    
    def build_all(self) -> Dict[str, nx.DiGraph]:
        """Build all graph types"""
        print("\n🔨 Building graphs...")
        
        self.graphs['communication'] = self.build_communication_graph()
        print(f"  ✅ Communication: {self.graphs['communication'].number_of_nodes()} nodes, "
              f"{self.graphs['communication'].number_of_edges()} edges")
        
        self.graphs['task'] = self.build_task_graph()
        print(f"  ✅ Task: {self.graphs['task'].number_of_nodes()} nodes, "
              f"{self.graphs['task'].number_of_edges()} edges")
        
        self.graphs['workflow'] = self.build_workflow_graph()
        print(f"  ✅ Workflow: {self.graphs['workflow'].number_of_nodes()} nodes, "
              f"{self.graphs['workflow'].number_of_edges()} edges")
        
        return self.graphs
    
    def get_person_info(self, person_id: str) -> Dict:
        """Get information about a person"""
        for person in self.node_types.get('person', []):
            if person['id'] == person_id:
                return person['attributes']
        return {}