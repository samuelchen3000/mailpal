"""
Assignment Edge Builder
Creates directional edges representing task assignments and completions
"""

from typing import List, Dict, Any
from src.schemas.edge_schema import TaskEdge, EdgeType
from src.schemas.node_schema import TaskNode
from datetime import datetime


class AssignmentEdgeBuilder:
    """
    Builds directional assignment edges
    Creates ASSIGNS_TASK, ASSIGNED_TO, COMPLETES_TASK relationships
    """
    
    def __init__(self):
        self.edges = []
    
    def build_assignment_edges(self, task_node: TaskNode) -> List[TaskEdge]:
        """
        Build assignment edges for a task
        
        Creates:
        - Assigner -> Task (ASSIGNS_TASK)
        - Task -> Assignee (ASSIGNED_TO)
        
        Args:
            task_node: TaskNode object
            
        Returns:
            List of TaskEdge objects
        """
        edges = []
        
        # Create ASSIGNS_TASK edge (Person -> Task)
        if task_node.assigner:
            assign_edge = TaskEdge(
                source=task_node.assigner,
                target=task_node.node_id,
                edge_type=EdgeType.ASSIGNS_TASK,
                task_id=task_node.node_id,
                priority=task_node.priority,
                status=task_node.status,
                timestamp=task_node.created_at,
                weight=1.0
            )
            edges.append(assign_edge)
        
        # Create ASSIGNED_TO edge (Task -> Person)
        if task_node.assignee:
            assigned_edge = TaskEdge(
                source=task_node.node_id,
                target=task_node.assignee,
                edge_type=EdgeType.ASSIGNED_TO,
                task_id=task_node.node_id,
                priority=task_node.priority,
                status=task_node.status,
                timestamp=task_node.created_at,
                weight=1.0
            )
            edges.append(assigned_edge)
        
        self.edges.extend(edges)
        return edges
    
    def build_dependency_edges(self, task_node: TaskNode) -> List[TaskEdge]:
        """
        Build dependency edges between tasks
        
        Creates:
        - Task A -> Task B (DEPENDS_ON)
        - Task B -> Task A (BLOCKS)
        
        Args:
            task_node: TaskNode with depends_on list
            
        Returns:
            List of TaskEdge objects
        """
        edges = []
        
        for dependency_task_id in task_node.depends_on:
            # Task depends on another task
            depends_edge = TaskEdge(
                source=task_node.node_id,
                target=dependency_task_id,
                edge_type=EdgeType.DEPENDS_ON,
                task_id=task_node.node_id,
                priority=task_node.priority,
                status=task_node.status,
                weight=1.0,
                metadata={"dependency_type": "blocking"}
            )
            edges.append(depends_edge)
            
            # Create reverse BLOCKS edge
            blocks_edge = TaskEdge(
                source=dependency_task_id,
                target=task_node.node_id,
                edge_type=EdgeType.BLOCKS,
                task_id=dependency_task_id,
                priority=task_node.priority,
                weight=1.0,
                metadata={"blocks_task": task_node.node_id}
            )
            edges.append(blocks_edge)
        
        self.edges.extend(edges)
        return edges
    
    def build_completion_edge(self, task_node: TaskNode, completer_id: str) -> TaskEdge:
        """
        Build completion edge when task is completed
        
        Creates:
        - Person -> Task (COMPLETES_TASK)
        
        Args:
            task_node: TaskNode that was completed
            completer_id: Node ID of person who completed it
            
        Returns:
            TaskEdge object
        """
        completion_edge = TaskEdge(
            source=completer_id,
            target=task_node.node_id,
            edge_type=EdgeType.COMPLETES_TASK,
            task_id=task_node.node_id,
            status="completed",
            timestamp=datetime.now(),
            weight=1.0
        )
        
        self.edges.append(completion_edge)
        return completion_edge
    
    def build_edges_for_tasks(self, tasks: List[TaskNode]) -> List[TaskEdge]:
        """Build all assignment and dependency edges for task list"""
        all_edges = []
        
        for task in tasks:
            # Assignment edges
            edges = self.build_assignment_edges(task)
            all_edges.extend(edges)
            
            # Dependency edges
            if task.depends_on:
                dep_edges = self.build_dependency_edges(task)
                all_edges.extend(dep_edges)
        
        return all_edges
    
    def get_all_edges(self) -> List[TaskEdge]:
        """Return all edges"""
        return self.edges
    
    def clear_edges(self):
        """Clear all edges"""
        self.edges = []