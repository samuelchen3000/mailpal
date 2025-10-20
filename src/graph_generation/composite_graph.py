"""
composite_graph.py - Generate composite views showing all people and tasks together
"""
import networkx as nx
from typing import Dict, List, Set
from datetime import datetime


class CompositeGraphGenerator:
    """Generate composite graphs showing entire organization"""
    
    def __init__(self, graph_builder):
        self.builder = graph_builder
        self.graphs = graph_builder.graphs
    
    def create_full_task_network(self) -> nx.DiGraph:
        """
        Create a composite graph showing all people and their tasks
        
        Returns:
            NetworkX graph with all people, tasks, and relationships
        """
        G = nx.DiGraph()
        
        # Get workflow graph (has people and tasks)
        workflow = self.graphs.get('workflow', nx.DiGraph())
        
        # Add all nodes and edges from workflow
        G.add_nodes_from(workflow.nodes(data=True))
        G.add_edges_from(workflow.edges(data=True))
        
        # Enhance with communication data
        comm_graph = self.graphs.get('communication', nx.DiGraph())
        
        for person1, person2, data in comm_graph.edges(data=True):
            if person1 in G and person2 in G:
                # Add communication strength as edge attribute
                if G.has_edge(person1, person2):
                    G[person1][person2]['comm_weight'] = data.get('weight', 1.0)
                else:
                    G.add_edge(person1, person2, 
                              edge_type='communicates_with',
                              comm_weight=data.get('weight', 1.0))
        
        return G
    
    def create_email_thread_network(self, thread_id: str = None) -> nx.DiGraph:
        """
        Create graph for a specific email thread or all threads
        
        Args:
            thread_id: Optional thread ID to filter by
            
        Returns:
            Graph showing email thread participants and related tasks
        """
        G = nx.DiGraph()
        
        # Get all edges with thread information
        for edge in self.builder.edges:
            edge_thread = edge.get('attributes', {}).get('thread_id')
            
            if thread_id is None or edge_thread == thread_id:
                source = edge['source']
                target = edge['target']
                
                # Add nodes if they don't exist
                for node_id in [source, target]:
                    if node_id not in G:
                        # Find node data
                        for node in self.builder.nodes:
                            if node['id'] == node_id:
                                G.add_node(node_id, **node['attributes'])
                                break
                
                # Add edge
                if source in G and target in G:
                    G.add_edge(source, target, **edge.get('attributes', {}))
        
        return G
    
    def create_team_collaboration_network(self) -> nx.DiGraph:
        """
        Create a network showing how team members collaborate
        
        Returns:
            Graph with people as nodes, collaboration strength as edges
        """
        G = nx.DiGraph()
        
        # Get all people
        for person in self.builder.node_types.get('person', []):
            G.add_node(person['id'], **person['attributes'])
        
        # Add collaboration edges
        workflow = self.graphs.get('workflow', nx.DiGraph())
        
        # Count shared tasks between people
        collaboration_count = {}
        
        for person1 in G.nodes():
            for person2 in G.nodes():
                if person1 >= person2:  # Avoid duplicates
                    continue
                
                # Find tasks where both are involved
                shared_tasks = []
                
                for node, data in workflow.nodes(data=True):
                    if data.get('type') == 'task':
                        assigner = data.get('assigner')
                        assignee = data.get('assignee')
                        
                        if ((assigner == person1 and assignee == person2) or
                            (assigner == person2 and assignee == person1)):
                            shared_tasks.append(node)
                
                if shared_tasks:
                    key = (person1, person2)
                    collaboration_count[key] = len(shared_tasks)
        
        # Add edges for collaborations
        for (person1, person2), count in collaboration_count.items():
            G.add_edge(person1, person2, 
                      weight=count,
                      shared_tasks=count,
                      edge_type='collaborates_on')
        
        # Add communication strength
        comm_graph = self.graphs.get('communication', nx.DiGraph())
        for person1, person2, data in comm_graph.edges(data=True):
            if person1 in G and person2 in G:
                if G.has_edge(person1, person2):
                    G[person1][person2]['comm_count'] = data.get('count', 0)
                elif G.has_edge(person2, person1):
                    G[person2][person1]['comm_count'] = data.get('count', 0)
        
        return G
    
    def create_priority_network(self) -> nx.DiGraph:
        """
        Create a network showing only high-priority tasks and dependencies
        
        Returns:
            Graph filtered to high-priority items
        """
        full_network = self.create_full_task_network()
        G = nx.DiGraph()
        
        # Find high-priority tasks
        high_priority_nodes = set()
        
        for node, data in full_network.nodes(data=True):
            if data.get('type') == 'task':
                if data.get('priority') == 'high' and data.get('status') == 'open':
                    high_priority_nodes.add(node)
                    
                    # Also add assigners and assignees
                    assigner = data.get('assigner')
                    assignee = data.get('assignee')
                    if assigner:
                        high_priority_nodes.add(assigner)
                    if assignee:
                        high_priority_nodes.add(assignee)
        
        # Create subgraph with only high-priority items
        G = full_network.subgraph(high_priority_nodes).copy()
        
        return G
    
    def create_deadline_network(self, days_ahead: int = 7) -> nx.DiGraph:
        """
        Create a network showing tasks due within specified days
        
        Args:
            days_ahead: Number of days to look ahead
            
        Returns:
            Graph with upcoming deadline tasks
        """
        full_network = self.create_full_task_network()
        G = nx.DiGraph()
        
        # Current date
        now = datetime.now()
        
        # Find tasks with upcoming deadlines
        deadline_nodes = set()
        
        for node, data in full_network.nodes(data=True):
            if data.get('type') == 'task' and data.get('status') == 'open':
                due_date_str = data.get('due_date')
                
                if due_date_str and due_date_str != 'No deadline':
                    try:
                        due_date = datetime.fromisoformat(due_date_str.replace('Z', '+00:00'))
                        days_until = (due_date - now).days
                        
                        if 0 <= days_until <= days_ahead:
                            deadline_nodes.add(node)
                            
                            # Add related people
                            assigner = data.get('assigner')
                            assignee = data.get('assignee')
                            if assigner:
                                deadline_nodes.add(assigner)
                            if assignee:
                                deadline_nodes.add(assignee)
                    except:
                        pass
        
        # Create subgraph
        if deadline_nodes:
            G = full_network.subgraph(deadline_nodes).copy()
        
        return G
    
    def get_network_stats(self, graph: nx.DiGraph) -> Dict:
        """
        Calculate statistics for a network
        
        Args:
            graph: NetworkX graph
            
        Returns:
            Dictionary of statistics
        """
        stats = {
            'total_nodes': graph.number_of_nodes(),
            'total_edges': graph.number_of_edges(),
            'people_count': 0,
            'task_count': 0,
            'open_task_count': 0,
            'high_priority_count': 0,
            'density': 0.0,
            'avg_degree': 0.0
        }
        
        # Count node types
        for node, data in graph.nodes(data=True):
            node_type = data.get('type')
            if node_type == 'person':
                stats['people_count'] += 1
            elif node_type == 'task':
                stats['task_count'] += 1
                if data.get('status') == 'open':
                    stats['open_task_count'] += 1
                if data.get('priority') == 'high':
                    stats['high_priority_count'] += 1
        
        # Graph metrics
        if graph.number_of_nodes() > 1:
            stats['density'] = nx.density(graph)
            stats['avg_degree'] = sum(dict(graph.degree()).values()) / graph.number_of_nodes()
        
        return stats
    
    def identify_critical_people(self, graph: nx.DiGraph, top_n: int = 5) -> List[tuple]:
        """
        Identify most critical people in the network
        
        Args:
            graph: NetworkX graph
            top_n: Number of top people to return
            
        Returns:
            List of (person_id, centrality_score) tuples
        """
        # Calculate betweenness centrality
        betweenness = nx.betweenness_centrality(graph)
        
        # Filter to only people
        people_centrality = {
            node: score for node, score in betweenness.items()
            if graph.nodes[node].get('type') == 'person'
        }
        
        # Sort and return top N
        sorted_people = sorted(people_centrality.items(), 
                              key=lambda x: x[1], 
                              reverse=True)
        
        return sorted_people[:top_n]
    
    def identify_bottleneck_tasks(self, graph: nx.DiGraph, top_n: int = 5) -> List[tuple]:
        """
        Identify tasks that are blocking the most work
        
        Args:
            graph: NetworkX graph
            top_n: Number of top tasks to return
            
        Returns:
            List of (task_id, blocked_count) tuples
        """
        bottlenecks = []
        
        for node, data in graph.nodes(data=True):
            if data.get('type') == 'task' and data.get('status') == 'open':
                # Count how many tasks this blocks
                successors = list(graph.successors(node))
                blocked_count = len([s for s in successors 
                                    if graph.nodes[s].get('type') == 'task'])
                
                if blocked_count > 0:
                    bottlenecks.append((node, blocked_count))
        
        # Sort by blocked count
        bottlenecks.sort(key=lambda x: x[1], reverse=True)
        
        return bottlenecks[:top_n]