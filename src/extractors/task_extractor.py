"""
Task/To-Do Entity Extractor
Extracts action items and tasks from email content
"""

from typing import List, Dict, Any
from src.extractors.base_extractor import BaseExtractor
from src.schemas.node_schema import TaskNode, NodeType
from datetime import datetime
import hashlib


class TaskExtractor(BaseExtractor):
    """
    Extracts task/to-do entities using:
    1. Pattern matching for explicit markers
    2. NLP for action items
    3. Assignment pattern recognition
    """
    
    def __init__(self, nlp_processor=None, pattern_matcher=None):
        super().__init__(nlp_processor, pattern_matcher)
        self.task_cache = {}
    
    def get_node_type(self) -> str:
        return NodeType.TASK
    
    def extract(self, email_data: Dict[str, Any]) -> List[TaskNode]:
        """
        Extract task entities from email
        
        Args:
            email_data: Dict with keys: from, to, subject, body, date, message_id
            
        Returns:
            List of TaskNode objects
        """
        tasks = []
        body_text = email_data.get("body", "")
        
        if not body_text:
            return tasks
        
        # Extract using pattern matcher
        if self.pattern_matcher:
            tasks.extend(self._extract_with_patterns(body_text, email_data))
        
        # Extract using NLP
        if self.nlp_processor:
            tasks.extend(self._extract_with_nlp(body_text, email_data))
        
        return tasks
    
    def _extract_with_patterns(self, body_text: str, email_data: Dict[str, Any]) -> List[TaskNode]:
        """Extract tasks using pattern matching"""
        tasks = []
        
        # Get all pattern-based extractions
        pattern_results = self.pattern_matcher.extract_all_patterns(body_text)
        
        # Process to-do items
        for todo in pattern_results.get("todos", []):
            task_node = self._create_task_node(
                description=todo["text"],
                priority=todo.get("priority", "medium"),
                source="pattern_match",
                email_data=email_data
            )
            if task_node:
                tasks.append(task_node)
        
        # Process assignments
        for assignment in pattern_results.get("assignments", []):
            task_node = self._create_task_node(
                description=assignment.get("task", "Unspecified task"),
                assignee_name=assignment.get("assignee"),
                source="assignment_pattern",
                email_data=email_data
            )
            if task_node:
                tasks.append(task_node)
        
        # Enrich tasks with deadlines
        deadlines = pattern_results.get("deadlines", [])
        if deadlines and tasks:
            # Assign nearest deadline to tasks
            self._assign_deadlines_to_tasks(tasks, deadlines)
        
        return tasks
    
    def _extract_with_nlp(self, body_text: str, email_data: Dict[str, Any]) -> List[TaskNode]:
        """Extract tasks using NLP analysis"""
        tasks = []
        
        doc = self.nlp_processor.process_text(body_text)
        action_items = self.nlp_processor.extract_action_items(doc)
        
        for action_item in action_items:
            task_node = self._create_task_node(
                description=action_item["text"],
                source="nlp_extraction",
                email_data=email_data
            )
            if task_node:
                tasks.append(task_node)
        
        return tasks
    
    def _create_task_node(
        self, 
        description: str, 
        priority: str = "medium",
        assignee_name: str = None,
        source: str = None,
        email_data: Dict[str, Any] = None
    ) -> TaskNode:
        """Create a TaskNode from extracted information"""
        
        # Generate unique ID based on description
        task_id = self._generate_task_id(description)
        
        # Check if already exists
        if task_id in self.task_cache:
            return None
        
        # Determine assignee ID if name provided
        assignee_id = None
        if assignee_name:
            assignee_id = self._generate_node_id("person", assignee_name)
        
        # Determine assigner (typically the email sender)
        assigner_id = None
        if email_data and email_data.get("from"):
            assigner_id = self._generate_node_id("person", email_data["from"])
        
        task_node = TaskNode(
            node_id=task_id,
            label=description[:50] + "..." if len(description) > 50 else description,
            task_description=description,
            assignee=assignee_id,
            assigner=assigner_id,
            priority=priority,
            status="open",
            metadata={
                "source": source,
                "message_id": email_data.get("message_id") if email_data else None,
                "extracted_at": datetime.now().isoformat()
            }
        )
        
        self.task_cache[task_id] = task_node
        return task_node
    
    def _generate_task_id(self, description: str) -> str:
        """Generate unique task ID from description"""
        # Create hash of description for uniqueness
        desc_hash = hashlib.md5(description.encode()).hexdigest()[:8]
        return f"task_{desc_hash}"
    
    def _assign_deadlines_to_tasks(self, tasks: List[TaskNode], deadlines: List[Dict[str, Any]]):
        """Assign extracted deadlines to tasks based on proximity"""
        for task in tasks:
            # Find closest deadline (simple heuristic)
            if deadlines:
                # For now, assign first deadline found
                # More sophisticated: use text position proximity
                task.due_date = deadlines[0].get("parsed_date")
                task.metadata["deadline_text"] = deadlines[0].get("text")
    
    def extract_task_dependencies(self, email_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract task dependencies from email
        Returns list of dependency relationships
        """
        if not self.pattern_matcher:
            return []
        
        body_text = email_data.get("body", "")
        pattern_results = self.pattern_matcher.extract_all_patterns(body_text)
        
        return pattern_results.get("dependencies", [])
    
    def _process_doc(self, doc, field_name: str) -> List[Any]:
        """Process spaCy doc for action items"""
        return self.nlp_processor.extract_action_items(doc)
    
    def get_all_tasks(self) -> List[TaskNode]:
        """Return all cached tasks"""
        return list(self.task_cache.values())