"""
llm.py - LLM client and task generation logic
"""
import json
import os
import hashlib
from typing import Dict, List, Any, Optional
import networkx as nx
from openai import OpenAI


class LLMClient:
    """Handle LLM API calls with caching"""
    
    def __init__(self, api_key: str, model: str = "o1-mini", 
                 cache_enabled: bool = True, cache_dir: str = "./cache"):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.cache_enabled = cache_enabled
        self.cache_dir = cache_dir
        
        if cache_enabled:
            os.makedirs(cache_dir, exist_ok=True)
    
    def _get_cache_key(self, prompt: str) -> str:
        """Generate cache key from prompt"""
        return hashlib.md5(prompt.encode()).hexdigest()
    
    def _get_cached_response(self, cache_key: str) -> Optional[str]:
        """Retrieve cached response if exists"""
        if not self.cache_enabled:
            return None
        
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")
        if os.path.exists(cache_file):
            with open(cache_file, 'r') as f:
                data = json.load(f)
                print("  💾 Using cached response")
                return data['response']
        return None
    
    def _save_to_cache(self, cache_key: str, response: str):
        """Save response to cache"""
        if not self.cache_enabled:
            return
        
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.json")
        with open(cache_file, 'w') as f:
            json.dump({'response': response}, f)
    
    def generate(self, prompt: str) -> str:
        """
        Generate response from LLM
        
        Args:
            prompt: The prompt to send to the LLM
            
        Returns:
            LLM response text
        """
        cache_key = self._get_cache_key(prompt)
        
        # Check cache first
        cached = self._get_cached_response(cache_key)
        if cached:
            return cached
        
        # Call API
        print(f"  🤖 Calling {self.model}...")
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            result = response.choices[0].message.content
            
            # Cache the response
            self._save_to_cache(cache_key, result)
            
            return result
            
        except Exception as e:
            print(f"❌ LLM API Error: {e}")
            return ""


class TaskGenerator:
    """Generate new tasks from graph analysis using LLM"""
    
    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client
    
    def graph_to_text(self, subgraph: nx.DiGraph, person_id: str, person_info: Dict) -> str:
        """
        Convert graph structure to natural language description
        
        Args:
            subgraph: NetworkX graph for the person
            person_id: Person's ID
            person_info: Dictionary with person attributes
            
        Returns:
            Text description of the graph
        """
        person_name = person_info.get('name', person_id)
        
        # Collect tasks
        tasks = []
        for node, data in subgraph.nodes(data=True):
            if data.get('type') == 'task':
                task_info = {
                    'id': node,
                    'label': data.get('label', 'Untitled task'),
                    'status': data.get('status', 'open'),
                    'priority': data.get('priority', 'medium'),
                    'due_date': data.get('due_date', 'No deadline'),
                    'assigner': data.get('assigner', ''),
                    'assignee': data.get('assignee', '')
                }
                tasks.append(task_info)
        
        # Collect connections (who they work with)
        collaborators = set()
        for node in subgraph.nodes():
            if node != person_id and subgraph.nodes[node].get('type') == 'person':
                collaborators.add(subgraph.nodes[node].get('name', node))
        
        # Build narrative
        narrative = f"# Task Analysis for {person_name}\n\n"
        narrative += f"## Current Workload\n"
        narrative += f"Total tasks: {len(tasks)}\n"
        
        # Group by status
        open_tasks = [t for t in tasks if t['status'] == 'open']
        high_priority = [t for t in open_tasks if t['priority'] == 'high']
        
        narrative += f"Open tasks: {len(open_tasks)}\n"
        narrative += f"High priority: {len(high_priority)}\n\n"
        
        # List tasks
        narrative += "## Task Details\n\n"
        for task in open_tasks:
            narrative += f"- **{task['label']}**\n"
            narrative += f"  - Priority: {task['priority']}\n"
            narrative += f"  - Due: {task['due_date']}\n"
            if task['assignee'] and task['assignee'] != person_id:
                narrative += f"  - Assigned to: {task['assignee']}\n"
            narrative += "\n"
        
        # Add collaboration context
        if collaborators:
            narrative += f"## Collaborators\n"
            narrative += f"{person_name} is working with: {', '.join(collaborators)}\n\n"
        
        return narrative
    
    def generate_next_steps(self, subgraph: nx.DiGraph, person_id: str, 
                           person_info: Dict) -> List[Dict]:
        """
        Generate next step recommendations using LLM
        
        Args:
            subgraph: Person's task subgraph
            person_id: Person's ID
            person_info: Person attributes
            
        Returns:
            List of new task dictionaries
        """
        person_name = person_info.get('name', person_id)
        
        # Convert graph to text
        graph_text = self.graph_to_text(subgraph, person_id, person_info)
        
        # Build prompt
        prompt = f"""{graph_text}

## Your Task
You are a task management AI assistant. Based on the above task analysis:

1. Identify the most critical tasks that need attention
2. Suggest 3-5 new actionable next steps
3. Consider dependencies, priorities, and deadlines
4. Think about what would unblock other work

Return your response as a JSON object with this structure:
{{
  "analysis": "Brief analysis of current situation",
  "next_steps": [
    {{
      "task": "Clear, actionable task description",
      "priority": "high|medium|low",
      "reasoning": "Why this task is important",
      "depends_on": ["task_id if applicable, or null"]
    }}
  ],
  "priorities": ["task_id in priority order"]
}}

Focus on practical, actionable tasks that {person_name} can do now.
"""
        
        # Call LLM
        print(f"\n🧠 Generating next steps for {person_name}...")
        response = self.llm.generate(prompt)
        
        # Parse response
        try:
            # Try to extract JSON from response
            result = self._extract_json(response)
            
            if result and 'next_steps' in result:
                print(f"  ✅ Generated {len(result['next_steps'])} new tasks")
                return result['next_steps']
            else:
                print("  ⚠️  Could not parse LLM response")
                return []
                
        except Exception as e:
            print(f"  ❌ Error parsing LLM response: {e}")
            return []
    
    def _extract_json(self, text: str) -> Optional[Dict]:
        """Extract JSON from LLM response text"""
        # Try to find JSON in the response
        try:
            # First try: direct parse
            return json.loads(text)
        except:
            pass
        
        # Second try: find JSON block
        import re
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except:
                pass
        
        return None
    
    def add_tasks_to_graph(self, subgraph: nx.DiGraph, new_tasks: List[Dict], 
                          person_id: str) -> nx.DiGraph:
        """
        Add LLM-generated tasks to the graph
        
        Args:
            subgraph: Existing graph
            new_tasks: List of new task dicts from LLM
            person_id: Person who owns these tasks
            
        Returns:
            Updated graph with new tasks
        """
        G = subgraph.copy()
        
        for i, task in enumerate(new_tasks):
            # Create unique task ID
            task_id = f"llm_task_{person_id}_{i}"
            
            # Add task node
            G.add_node(
                task_id,
                type='task',
                label=task.get('task', 'Untitled'),
                status='open',
                priority=task.get('priority', 'medium'),
                reasoning=task.get('reasoning', ''),
                generated_by='llm',
                assignee=person_id
            )
            
            # Add edge from person to task
            G.add_edge(person_id, task_id, edge_type='assigns_task')
        
        print(f"  ✅ Added {len(new_tasks)} tasks to graph")
        return G