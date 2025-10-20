"""
flowchart.py - Generate Mermaid flowcharts from graphs
"""
import os
from typing import Dict, List
import networkx as nx


class FlowchartGenerator:
    """Generate Mermaid flowcharts from task graphs"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.output_dir = config.get('flowchart', {}).get('output_dir', './output')
        self.colors = config.get('flowchart', {}).get('colors', {})
        self.max_tasks = config.get('flowchart', {}).get('max_tasks', 25)
        self.show_completed = config.get('flowchart', {}).get('show_completed', False)
        
        os.makedirs(self.output_dir, exist_ok=True)
    
    def _sanitize_id(self, node_id: str) -> str:
        """Sanitize node ID for Mermaid"""
        return node_id.replace('-', '_').replace('@', '_at_').replace('.', '_').replace('/', '_')
    
    def _truncate_label(self, label: str, max_length: int = 50) -> str:
        """Truncate label to fit in flowchart"""
        if len(label) > max_length:
            return label[:max_length-3] + "..."
        return label
    
    def generate_mermaid(self, subgraph: nx.DiGraph, person_id: str, 
                        person_name: str) -> str:
        """
        Generate Mermaid flowchart syntax
        
        Args:
            subgraph: NetworkX graph with tasks
            person_id: Person's ID
            person_name: Person's display name
            
        Returns:
            Mermaid diagram syntax as string
        """
        mermaid = ["graph TD"]
        
        # Add start node
        start_id = "START"
        mermaid.append(f"    {start_id}([{person_name}'s Tasks])")
        
        # Collect tasks
        tasks = []
        for node, data in subgraph.nodes(data=True):
            if data.get('type') == 'task':
                status = data.get('status', 'open')
                
                # Filter completed if needed
                if status != 'open' and not self.show_completed:
                    continue
                
                tasks.append({
                    'id': node,
                    'data': data
                })
        
        # Limit tasks
        if len(tasks) > self.max_tasks:
            tasks = tasks[:self.max_tasks]
            print(f"  ⚠️  Limiting to {self.max_tasks} tasks for readability")
        
        # Group by priority and status
        high_priority = []
        medium_priority = []
        low_priority = []
        completed = []
        llm_generated = []
        
        for task in tasks:
            data = task['data']
            priority = data.get('priority', 'medium')
            status = data.get('status', 'open')
            is_llm = data.get('generated_by') == 'llm'
            
            if is_llm:
                llm_generated.append(task)
            elif status != 'open':
                completed.append(task)
            elif priority == 'high':
                high_priority.append(task)
            elif priority == 'low':
                low_priority.append(task)
            else:
                medium_priority.append(task)
        
        # Generate nodes
        def add_task_node(task: Dict, style_class: str = None):
            node_id = self._sanitize_id(task['id'])
            data = task['data']
            label = self._truncate_label(data.get('label', 'Untitled'))
            
            # Add due date if present
            due_date = data.get('due_date')
            if due_date and due_date != 'No deadline':
                label += f"\\nDue: {due_date[:10]}"
            
            # Add reasoning for LLM tasks
            reasoning = data.get('reasoning', '')
            if reasoning:
                short_reasoning = self._truncate_label(reasoning, 30)
                label += f"\\n💡 {short_reasoning}"
            
            if style_class:
                mermaid.append(f"    {node_id}[\"{label}\"]:::{style_class}")
            else:
                mermaid.append(f"    {node_id}[\"{label}\"]")
            
            return node_id
        
        # Add LLM-generated tasks (most important)
        llm_ids = []
        if llm_generated:
            mermaid.append("")
            mermaid.append("    %% LLM-Generated Next Steps")
            for task in llm_generated:
                node_id = add_task_node(task, "llm")
                llm_ids.append(node_id)
        
        # Add high priority tasks
        high_ids = []
        if high_priority:
            mermaid.append("")
            mermaid.append("    %% High Priority")
            for task in high_priority:
                node_id = add_task_node(task, "high")
                high_ids.append(node_id)
        
        # Add medium priority tasks
        medium_ids = []
        if medium_priority:
            mermaid.append("")
            mermaid.append("    %% Medium Priority")
            for task in medium_priority:
                node_id = add_task_node(task)
                medium_ids.append(node_id)
        
        # Add low priority tasks
        low_ids = []
        if low_priority:
            mermaid.append("")
            mermaid.append("    %% Low Priority")
            for task in low_priority:
                node_id = add_task_node(task, "low")
                low_ids.append(node_id)
        
        # Add completed tasks
        completed_ids = []
        if completed and self.show_completed:
            mermaid.append("")
            mermaid.append("    %% Completed")
            for task in completed:
                node_id = add_task_node(task, "completed")
                completed_ids.append(node_id)
        
        # Add edges from START
        mermaid.append("")
        mermaid.append("    %% Connections")
        
        # Connect LLM tasks with special styling
        for node_id in llm_ids:
            mermaid.append(f"    {start_id} -.-> {node_id}")
        
        # Connect other tasks
        for node_id in high_ids + medium_ids + low_ids:
            mermaid.append(f"    {start_id} --> {node_id}")
        
        # Add dependencies if they exist in the graph
        task_ids = [self._sanitize_id(t['id']) for t in tasks]
        for source, target, data in subgraph.edges(data=True):
            src_sanitized = self._sanitize_id(source)
            tgt_sanitized = self._sanitize_id(target)
            
            if src_sanitized in task_ids and tgt_sanitized in task_ids:
                mermaid.append(f"    {src_sanitized} --> {tgt_sanitized}")
        
        # Add styling classes
        mermaid.append("")
        mermaid.append("    %% Styling")
        mermaid.append(f"    classDef high fill:{self.colors.get('high_priority', '#ff6b6b')},stroke:#333,stroke-width:2px")
        mermaid.append(f"    classDef low fill:{self.colors.get('low_priority', '#51cf66')},stroke:#333,stroke-width:2px")
        mermaid.append(f"    classDef completed fill:{self.colors.get('completed', '#a0a0a0')},stroke:#333,stroke-width:1px")
        mermaid.append(f"    classDef llm fill:#9775fa,stroke:#5f3dc4,stroke-width:3px,color:#fff")
        
        return "\n".join(mermaid)
    
    def generate_html(self, mermaid_code: str, person_name: str) -> str:
        """
        Wrap Mermaid code in HTML template
        
        Args:
            mermaid_code: Mermaid diagram syntax
            person_name: Person's display name
            
        Returns:
            Complete HTML document
        """
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Task Flowchart - {person_name}</title>
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background: #f5f5f5;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #333;
            margin-bottom: 10px;
        }}
        .subtitle {{
            color: #666;
            margin-bottom: 30px;
        }}
        .legend {{
            display: flex;
            gap: 20px;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }}
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        .legend-box {{
            width: 20px;
            height: 20px;
            border-radius: 3px;
            border: 1px solid #333;
        }}
        .mermaid-container {{
            margin-top: 30px;
            overflow-x: auto;
        }}
        .footer {{
            margin-top: 30px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
            color: #666;
            font-size: 14px;
        }}
    </style>
    <script>
        mermaid.initialize({{ 
            startOnLoad: true,
            theme: 'default',
            flowchart: {{ 
                useMaxWidth: true,
                htmlLabels: true,
                curve: 'basis'
            }}
        }});
    </script>
</head>
<body>
    <div class="container">
        <h1>📋 Task Flowchart: {person_name}</h1>
        <p class="subtitle">Generated with AI-powered task analysis</p>
        
        <div class="legend">
            <div class="legend-item">
                <div class="legend-box" style="background: #9775fa; border-color: #5f3dc4;"></div>
                <span>🤖 AI-Suggested Tasks</span>
            </div>
            <div class="legend-item">
                <div class="legend-box" style="background: {self.colors.get('high_priority', '#ff6b6b')};"></div>
                <span>High Priority</span>
            </div>
            <div class="legend-item">
                <div class="legend-box" style="background: {self.colors.get('medium_priority', '#ffd93d')};"></div>
                <span>Medium Priority</span>
            </div>
            <div class="legend-item">
                <div class="legend-box" style="background: {self.colors.get('low_priority', '#51cf66')};"></div>
                <span>Low Priority</span>
            </div>
            <div class="legend-item">
                <div class="legend-box" style="background: {self.colors.get('completed', '#a0a0a0')};"></div>
                <span>Completed</span>
            </div>
        </div>
        
        <div class="mermaid-container">
            <div class="mermaid">
{mermaid_code}
            </div>
        </div>
        
        <div class="footer">
            Generated by Graph Pipeline | Powered by NetworkX & OpenAI
        </div>
    </div>
</body>
</html>"""
        return html
    
    def export(self, subgraph: nx.DiGraph, person_id: str, 
              person_name: str) -> str:
        """
        Generate and export flowchart
        
        Args:
            subgraph: NetworkX graph with tasks
            person_id: Person's ID
            person_name: Person's display name
            
        Returns:
            Path to exported HTML file
        """
        print(f"\n📊 Generating flowchart for {person_name}...")
        
        # Generate Mermaid code
        mermaid_code = self.generate_mermaid(subgraph, person_id, person_name)
        
        # Generate HTML
        html = self.generate_html(mermaid_code, person_name)
        
        # Save to file
        safe_name = person_id.replace('@', '_at_').replace('.', '_')
        output_file = os.path.join(self.output_dir, f"{safe_name}_flowchart.html")
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html)
        
        print(f"  ✅ Saved to: {output_file}")
        
        # Also save raw Mermaid
        mermaid_file = os.path.join(self.output_dir, f"{safe_name}_flowchart.mmd")
        with open(mermaid_file, 'w', encoding='utf-8') as f:
            f.write(mermaid_code)
        
        return output_file