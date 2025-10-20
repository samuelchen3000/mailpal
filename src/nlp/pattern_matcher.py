"""
Pattern Matcher for Custom Entity Extraction
Uses regex and rule-based patterns for email-specific entities
"""

import re
from typing import List, Dict, Any, Pattern
from datetime import datetime
import dateparser


class PatternMatcher:
    """
    Rule-based pattern matching for entities not well-handled by spaCy
    Particularly useful for structured information in emails
    """
    
    def __init__(self):
        # Compile patterns for efficiency
        self.patterns = self._compile_patterns()
    
    def _compile_patterns(self) -> Dict[str, Pattern]:
        """Compile all regex patterns"""
        return {
            "email": re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),
            "phone": re.compile(r'\b(\+\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b'),
            "url": re.compile(r'https?://(?:www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b(?:[-a-zA-Z0-9()@:%_\+.~#?&/=]*)'),
            "mention": re.compile(r'@([A-Za-z0-9_.-]+)'),
            "currency": re.compile(r'\$\s?\d+(?:,\d{3})*(?:\.\d{2})?'),
            "percentage": re.compile(r'\b\d+(?:\.\d+)?%'),
            "time": re.compile(r'\b(?:[01]?\d|2[0-3]):[0-5]\d(?:\s?[AaPp][Mm])?\b'),
            "todo_marker": re.compile(r'(?:TODO|TO-DO|ACTION ITEM|TASK):\s*(.+?)(?:\n|$)', re.IGNORECASE),
            "deadline": re.compile(r'(?:by|due|deadline|before)\s+([A-Za-z]+\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?)', re.IGNORECASE),
            "priority": re.compile(r'\b(urgent|high priority|critical|important|asap)\b', re.IGNORECASE),
        }
    
    def extract_todo_items(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract to-do items using multiple strategies:
        1. Explicit markers (TODO:, ACTION ITEM:)
        2. Imperative sentences
        3. Request patterns
        """
        todos = []
        
        # Strategy 1: Explicit markers
        for match in self.patterns["todo_marker"].finditer(text):
            todos.append({
                "text": match.group(1).strip(),
                "source": "explicit_marker",
                "start": match.start(),
                "end": match.end(),
                "priority": self._extract_priority(match.group(1))
            })
        
        # Strategy 2: Request patterns
        request_patterns = [
            r'(?:please|can you|could you|would you)\s+(.+?)(?:[.!?\n]|$)',
            r'(?:need to|should|must|have to)\s+(.+?)(?:[.!?\n]|$)',
            r'(?:let me know|confirm|verify|check)\s+(.+?)(?:[.!?\n]|$)',
        ]
        
        for pattern_str in request_patterns:
            pattern = re.compile(pattern_str, re.IGNORECASE)
            for match in pattern.finditer(text):
                task_text = match.group(1).strip()
                if len(task_text) > 10 and len(task_text) < 200:  # Reasonable length
                    todos.append({
                        "text": task_text,
                        "source": "request_pattern",
                        "start": match.start(),
                        "end": match.end(),
                        "priority": self._extract_priority(task_text)
                    })
        
        return self._deduplicate_todos(todos)
    
    def extract_deadlines(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract deadline information from text
        Returns parsed dates and context
        """
        deadlines = []
        
        for match in self.patterns["deadline"].finditer(text):
            date_text = match.group(1)
            parsed_date = dateparser.parse(date_text)
            
            if parsed_date:
                deadlines.append({
                    "text": match.group(0),
                    "date_string": date_text,
                    "parsed_date": parsed_date,
                    "start": match.start(),
                    "end": match.end()
                })
        
        return deadlines
    
    def extract_assignments(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract task assignments (who is assigned what)
        Looks for patterns like "John will handle X" or "assign to Sarah"
        """
        assignments = []
        
        assignment_patterns = [
            r'(?:assign(?:ed)?\s+to|delegat(?:e|ed)\s+to)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s+(?:will|should|can|to)\s+(.+?)(?:[.!?\n]|$)',
            r'@([A-Za-z0-9_.-]+)\s*[-:]\s*(.+?)(?:[.!?\n]|$)',
        ]
        
        for pattern_str in assignment_patterns:
            pattern = re.compile(pattern_str)
            for match in pattern.finditer(text):
                assignments.append({
                    "assignee": match.group(1).strip(),
                    "task": match.group(2).strip() if match.lastindex > 1 else None,
                    "start": match.start(),
                    "end": match.end()
                })
        
        return assignments
    
    def extract_dependencies(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract task dependencies
        Looks for "depends on", "blocked by", "waiting for" patterns
        """
        dependencies = []
        
        dependency_patterns = [
            r'(?:depends on|blocked by|waiting for|requires)\s+(.+?)(?:[.!?\n]|$)',
            r'(?:before|after|once)\s+(.+?)(?:[.!?\n]|$)',
        ]
        
        for pattern_str in dependency_patterns:
            pattern = re.compile(pattern_str, re.IGNORECASE)
            for match in pattern.finditer(text):
                dependencies.append({
                    "text": match.group(0).strip(),
                    "dependency": match.group(1).strip(),
                    "start": match.start(),
                    "end": match.end()
                })
        
        return dependencies
    
    def extract_events(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract event/meeting information
        """
        events = []
        
        # Meeting patterns
        meeting_patterns = [
            r'(?:meeting|call|conference)\s+(?:on|at)\s+([A-Za-z]+\s+\d{1,2})',
            r'(?:scheduled|planned)\s+for\s+([A-Za-z]+\s+\d{1,2})',
        ]
        
        for pattern_str in meeting_patterns:
            pattern = re.compile(pattern_str, re.IGNORECASE)
            for match in pattern.finditer(text):
                date_text = match.group(1)
                parsed_date = dateparser.parse(date_text)
                
                if parsed_date:
                    events.append({
                        "text": match.group(0),
                        "date_string": date_text,
                        "parsed_date": parsed_date,
                        "start": match.start(),
                        "end": match.end()
                    })
        
        return events
    
    def extract_monetary_values(self, text: str) -> List[Dict[str, Any]]:
        """Extract currency amounts from text"""
        amounts = []
        
        for match in self.patterns["currency"].finditer(text):
            amount_str = match.group(0).replace(', ', '').replace(',', '').strip()
            try:
                amount = float(amount_str)
                amounts.append({
                    "text": match.group(0),
                    "amount": amount,
                    "start": match.start(),
                    "end": match.end()
                })
            except ValueError:
                continue
        
        return amounts
    
    def extract_quantities(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract quantities with units (e.g., "500 lbs", "30 units")
        """
        quantity_pattern = re.compile(r'\b(\d+(?:,\d{3})*(?:\.\d+)?)\s+([a-zA-Z]+)\b')
        quantities = []
        
        for match in quantity_pattern.finditer(text):
            quantities.append({
                "text": match.group(0),
                "amount": match.group(1).replace(',', ''),
                "unit": match.group(2),
                "start": match.start(),
                "end": match.end()
            })
        
        return quantities
    
    def _extract_priority(self, text: str) -> str:
        """Determine priority level from text"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ["urgent", "asap", "critical", "immediately"]):
            return "urgent"
        elif any(word in text_lower for word in ["high priority", "important", "soon"]):
            return "high"
        elif any(word in text_lower for word in ["low priority", "whenever", "no rush"]):
            return "low"
        else:
            return "medium"
    
    def _deduplicate_todos(self, todos: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate or overlapping to-do items"""
        if not todos:
            return []
        
        # Sort by start position
        sorted_todos = sorted(todos, key=lambda x: x["start"])
        
        # Remove overlapping items
        unique_todos = [sorted_todos[0]]
        for todo in sorted_todos[1:]:
            # Check if this todo overlaps with the last unique one
            last_todo = unique_todos[-1]
            if todo["start"] > last_todo["end"]:
                unique_todos.append(todo)
            else:
                # Keep the one with explicit marker if present
                if todo["source"] == "explicit_marker" and last_todo["source"] != "explicit_marker":
                    unique_todos[-1] = todo
        
        return unique_todos
    
    def extract_all_patterns(self, text: str) -> Dict[str, List[Dict[str, Any]]]:
        """
        Run all extraction methods and return results
        """
        return {
            "emails": [{"text": email} for email in self.patterns["email"].findall(text)],
            "mentions": [{"text": mention} for mention in self.patterns["mention"].findall(text)],
            "todos": self.extract_todo_items(text),
            "deadlines": self.extract_deadlines(text),
            "assignments": self.extract_assignments(text),
            "dependencies": self.extract_dependencies(text),
            "events": self.extract_events(text),
            "amounts": self.extract_monetary_values(text),
            "quantities": self.extract_quantities(text),
        }