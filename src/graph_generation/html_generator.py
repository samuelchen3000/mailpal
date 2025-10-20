"""
html_generator.py - Generate comprehensive HTML visualizations
"""
import os
from typing import Dict, List
import networkx as nx
from datetime import datetime


class HTMLGenerator:
    """Generate various HTML visualizations for graphs"""
    
    def __init__(self, config: Dict, output_dir: str = "./output"):
        self.config = config
        self.output_dir = output_dir
        self.colors = config.get('flowchart', {}).get('colors', {})
        os.makedirs(output_dir, exist_ok=True)
    
    def _sanitize_id(self, node_id: str) -> str:
        """Sanitize node ID for Mermaid"""
        return node_id.replace('-', '_').replace('@', '_at_').replace('.', '_').replace('/', '_')
    
    def _truncate(self, text: str, length: int = 40) -> str:
        """Truncate text"""
        if len(text) > length:
            return text[:length-3] + "..."
        return text
    
    def generate_composite_graph_mermaid(self, graph: nx.DiGraph, title: str) -> str:
        """Generate Mermaid code for composite graph showing all people and tasks"""
        mermaid = [f"graph TD"]
        mermaid.append(f"    TITLE[{title}]:::title")
        mermaid.append("")
        
        # Separate people and tasks
        people = []
        tasks = []
        
        for node, data in graph.nodes(data=True):
            node_type = data.get('type')
            if node_type == 'person':
                people.append((node, data))
            elif node_type == 'task':
                tasks.append((node, data))
        
        # Add people nodes
        if people:
            mermaid.append("    %% People")
            for node_id, data in people:
                safe_id = self._sanitize_id(node_id)
                name = data.get('name', node_id)
                name = self._truncate(name, 20)
                mermaid.append(f"    {safe_id}[👤 {name}]:::person")
        
        # Add task nodes grouped by priority
        high_tasks = [(n, d) for n, d in tasks if d.get('priority') == 'high' and d.get('status') == 'open']
        medium_tasks = [(n, d) for n, d in tasks if d.get('priority') == 'medium' and d.get('status') == 'open']
        other_tasks = [(n, d) for n, d in tasks if (n, d) not in high_tasks and (n, d) not in medium_tasks]
        
        if high_tasks:
            mermaid.append("")
            mermaid.append("    %% High Priority Tasks")
            for node_id, data in high_tasks[:10]:  # Limit to 10 for readability
                safe_id = self._sanitize_id(node_id)
                label = self._truncate(data.get('label', 'Task'))
                mermaid.append(f"    {safe_id}[\"{label}\"]:::high")
        
        if medium_tasks:
            mermaid.append("")
            mermaid.append("    %% Medium Priority Tasks")
            for node_id, data in medium_tasks[:10]:
                safe_id = self._sanitize_id(node_id)
                label = self._truncate(data.get('label', 'Task'))
                mermaid.append(f"    {safe_id}[\"{label}\"]:::medium")
        
        # Add edges
        mermaid.append("")
        mermaid.append("    %% Relationships")
        
        edge_count = 0
        max_edges = 50  # Limit edges for readability
        
        for source, target, data in graph.edges(data=True):
            if edge_count >= max_edges:
                break
            
            src_safe = self._sanitize_id(source)
            tgt_safe = self._sanitize_id(target)
            edge_type = data.get('edge_type', '')
            
            if src_safe and tgt_safe:
                if 'assigns' in edge_type:
                    mermaid.append(f"    {src_safe} -->|assigns| {tgt_safe}")
                else:
                    mermaid.append(f"    {src_safe} --> {tgt_safe}")
                edge_count += 1
        
        # Styling
        mermaid.append("")
        mermaid.append("    %% Styling")
        mermaid.append("    classDef title fill:#667eea,stroke:#764ba2,stroke-width:3px,color:#fff,font-size:18px")
        mermaid.append("    classDef person fill:#4299e1,stroke:#2b6cb0,stroke-width:2px,color:#fff")
        mermaid.append(f"    classDef high fill:{self.colors.get('high_priority', '#ff6b6b')},stroke:#c92a2a,stroke-width:2px")
        mermaid.append(f"    classDef medium fill:{self.colors.get('medium_priority', '#ffd93d')},stroke:#f59f00,stroke-width:1px")
        
        return "\n".join(mermaid)
    
    def generate_team_collaboration_mermaid(self, graph: nx.DiGraph) -> str:
        """Generate Mermaid for team collaboration network"""
        mermaid = ["graph TD"]
        mermaid.append("    TITLE[Team Collaboration Network]:::title")
        mermaid.append("")
        
        # Add people
        for node, data in graph.nodes(data=True):
            safe_id = self._sanitize_id(node)
            name = self._truncate(data.get('name', node), 20)
            
            # Size by degree centrality
            degree = graph.degree(node)
            if degree > 5:
                mermaid.append(f"    {safe_id}[👤 {name}]:::hub")
            else:
                mermaid.append(f"    {safe_id}[👤 {name}]:::person")
        
        # Add collaboration edges with weights
        for source, target, data in graph.edges(data=True):
            src_safe = self._sanitize_id(source)
            tgt_safe = self._sanitize_id(target)
            weight = data.get('weight', 1)
            
            if weight >= 3:
                mermaid.append(f"    {src_safe} ===|{weight} tasks| {tgt_safe}")
            elif weight >= 2:
                mermaid.append(f"    {src_safe} ==|{weight} tasks| {tgt_safe}")
            else:
                mermaid.append(f"    {src_safe} -.->|{weight} task| {tgt_safe}")
        
        # Styling
        mermaid.append("")
        mermaid.append("    classDef title fill:#667eea,stroke:#764ba2,stroke-width:3px,color:#fff")
        mermaid.append("    classDef person fill:#4299e1,stroke:#2b6cb0,stroke-width:2px,color:#fff")
        mermaid.append("    classDef hub fill:#9f7aea,stroke:#6b46c1,stroke-width:3px,color:#fff,font-size:16px")
        
        return "\n".join(mermaid)
    
    def generate_priority_network_mermaid(self, graph: nx.DiGraph) -> str:
        """Generate Mermaid for high-priority tasks only"""
        mermaid = ["graph TD"]
        mermaid.append("    TITLE[🚨 High Priority Tasks & Dependencies]:::title")
        mermaid.append("")
        
        # Group by person
        person_tasks = {}
        for node, data in graph.nodes(data=True):
            if data.get('type') == 'task':
                assignee = data.get('assignee') or data.get('assigner')
                if assignee:
                    if assignee not in person_tasks:
                        person_tasks[assignee] = []
                    person_tasks[assignee].append((node, data))
        
        # Add nodes grouped by person
        for person_id, tasks in person_tasks.items():
            # Get person name
            person_data = graph.nodes.get(person_id, {})
            person_name = self._truncate(person_data.get('name', person_id), 20)
            person_safe = self._sanitize_id(person_id)
            
            mermaid.append(f"    %% {person_name}'s Tasks")
            mermaid.append(f"    {person_safe}[👤 {person_name}]:::person")
            
            for task_id, task_data in tasks:
                task_safe = self._sanitize_id(task_id)
                label = self._truncate(task_data.get('label', 'Task'), 30)
                due = task_data.get('due_date', '')
                if due and due != 'No deadline':
                    label += f"\\n⏰ {due[:10]}"
                
                mermaid.append(f"    {task_safe}[\"{label}\"]:::high")
                mermaid.append(f"    {person_safe} --> {task_safe}")
            
            mermaid.append("")
        
        # Add task dependencies
        mermaid.append("    %% Task Dependencies")
        for source, target, data in graph.edges(data=True):
            src_type = graph.nodes[source].get('type')
            tgt_type = graph.nodes[target].get('type')
            
            if src_type == 'task' and tgt_type == 'task':
                src_safe = self._sanitize_id(source)
                tgt_safe = self._sanitize_id(target)
                mermaid.append(f"    {src_safe} -.blocks.-> {tgt_safe}")
        
        # Styling
        mermaid.append("")
        mermaid.append("    classDef title fill:#c92a2a,stroke:#c92a2a,stroke-width:3px,color:#fff,font-size:18px")
        mermaid.append("    classDef person fill:#4299e1,stroke:#2b6cb0,stroke-width:2px,color:#fff")
        mermaid.append(f"    classDef high fill:{self.colors.get('high_priority', '#ff6b6b')},stroke:#c92a2a,stroke-width:3px")
        
        return "\n".join(mermaid)
    
    def generate_html_page(self, mermaid_code: str, title: str, 
                          description: str, stats: Dict = None) -> str:
        """Generate complete HTML page"""
        
        stats_html = ""
        if stats:
            stats_html = f"""
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-value">{stats.get('total_nodes', 0)}</div>
                <div class="stat-label">Total Nodes</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{stats.get('people_count', 0)}</div>
                <div class="stat-label">People</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{stats.get('task_count', 0)}</div>
                <div class="stat-label">Total Tasks</div>
            </div>
            <div class="stat-card highlight">
                <div class="stat-value">{stats.get('open_task_count', 0)}</div>
                <div class="stat-label">Open Tasks</div>
            </div>
            <div class="stat-card urgent">
                <div class="stat-value">{stats.get('high_priority_count', 0)}</div>
                <div class="stat-label">High Priority</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{stats.get('total_edges', 0)}</div>
                <div class="stat-label">Connections</div>
            </div>
        </div>
"""
        
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}
        
        .container {{
            max-width: 1600px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }}
        
        .header h1 {{
            font-size: 36px;
            margin-bottom: 10px;
            font-weight: 700;
        }}
        
        .header p {{
            font-size: 18px;
            opacity: 0.9;
        }}
        
        .content {{
            padding: 40px;
        }}
        
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 40px;
        }}
        
        .stat-card {{
            background: #f8f9fa;
            padding: 30px;
            border-radius: 15px;
            text-align: center;
            border: 2px solid #e9ecef;
            transition: transform 0.2s, box-shadow 0.2s;
        }}
        
        .stat-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }}
        
        .stat-card.highlight {{
            background: linear-gradient(135deg, #4299e1 0%, #3182ce 100%);
            color: white;
            border: none;
        }}
        
        .stat-card.urgent {{
            background: linear-gradient(135deg, #fc8181 0%, #f56565 100%);
            color: white;
            border: none;
        }}
        
        .stat-value {{
            font-size: 48px;
            font-weight: 700;
            margin-bottom: 10px;
        }}
        
        .stat-label {{
            font-size: 14px;
            text-transform: uppercase;
            letter-spacing: 1px;
            opacity: 0.8;
        }}
        
        .description {{
            background: #f8f9fa;
            padding: 25px;
            border-radius: 15px;
            margin-bottom: 30px;
            border-left: 4px solid #667eea;
        }}
        
        .description p {{
            color: #4a5568;
            line-height: 1.8;
            font-size: 16px;
        }}
        
        .mermaid-container {{
            background: white;
            padding: 30px;
            border-radius: 15px;
            border: 2px solid #e9ecef;
            overflow-x: auto;
            margin-top: 20px;
        }}
        
        .footer {{
            background: #f8f9fa;
            padding: 30px 40px;
            border-top: 2px solid #e9ecef;
            text-align: center;
            color: #718096;
            font-size: 14px;
        }}
        
        .timestamp {{
            margin-top: 10px;
            font-size: 12px;
            color: #a0aec0;
        }}
        
        .legend {{
            display: flex;
            flex-wrap: wrap;
            gap: 20px;
            margin-bottom: 30px;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 15px;
        }}
        
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        
        .legend-box {{
            width: 30px;
            height: 30px;
            border-radius: 5px;
            border: 2px solid #333;
        }}
        
        .legend-label {{
            font-size: 14px;
            color: #4a5568;
            font-weight: 500;
        }}
    </style>
    <script>
        mermaid.initialize({{ 
            startOnLoad: true,
            theme: 'default',
            flowchart: {{ 
                useMaxWidth: true,
                htmlLabels: true,
                curve: 'basis',
                padding: 20
            }}
        }});
    </script>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{title}</h1>
            <p>{description}</p>
        </div>
        
        <div class="content">
            {stats_html}
            
            <div class="legend">
                <div class="legend-item">
                    <div class="legend-box" style="background: #4299e1; border-color: #2b6cb0;"></div>
                    <span class="legend-label">👤 People</span>
                </div>
                <div class="legend-item">
                    <div class="legend-box" style="background: {self.colors.get('high_priority', '#ff6b6b')}; border-color: #c92a2a;"></div>
                    <span class="legend-label">🔴 High Priority</span>
                </div>
                <div class="legend-item">
                    <div class="legend-box" style="background: {self.colors.get('medium_priority', '#ffd93d')}; border-color: #f59f00;"></div>
                    <span class="legend-label">🟡 Medium Priority</span>
                </div>
                <div class="legend-item">
                    <div class="legend-box" style="background: {self.colors.get('low_priority', '#51cf66')}; border-color: #2f9e44;"></div>
                    <span class="legend-label">🟢 Low Priority</span>
                </div>
                <div class="legend-item">
                    <div class="legend-box" style="background: #9f7aea; border-color: #6b46c1;"></div>
                    <span class="legend-label">⭐ Key Person/Hub</span>
                </div>
            </div>
            
            <div class="mermaid-container">
                <div class="mermaid">
{mermaid_code}
                </div>
            </div>
        </div>
        
        <div class="footer">
            <div>Generated by MAILPAL Graph Pipeline</div>
            <div class="timestamp">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
        </div>
    </div>
</body>
</html>"""
        
        return html
    
    def generate_dashboard_index(self, graph_files: List[Dict]) -> str:
        """Generate an index/dashboard page linking to all graphs"""
        
        graph_cards = ""
        for graph_info in graph_files:
            icon = graph_info.get('icon', '📊')
            title = graph_info.get('title', 'Graph')
            description = graph_info.get('description', '')
            filename = graph_info.get('filename', '')
            stats = graph_info.get('stats', {})
            
            stats_html = ""
            if stats:
                stats_html = f"""
                <div class="card-stats">
                    <span class="badge">{stats.get('people_count', 0)} people</span>
                    <span class="badge">{stats.get('task_count', 0)} tasks</span>
                    <span class="badge urgent">{stats.get('high_priority_count', 0)} urgent</span>
                </div>
                """
            
            graph_cards += f"""
            <div class="graph-card">
                <div class="card-icon">{icon}</div>
                <div class="card-content">
                    <h3>{title}</h3>
                    <p>{description}</p>
                    {stats_html}
                    <a href="{filename}" class="card-link">View Graph →</a>
                </div>
            </div>
            """
        
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MAILPAL - Graph Dashboard</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 40px 20px;
        }}
        
        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}
        
        .header {{
            text-align: center;
            color: white;
            margin-bottom: 60px;
        }}
        
        .header h1 {{
            font-size: 48px;
            margin-bottom: 15px;
            font-weight: 700;
            text-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        
        .header p {{
            font-size: 20px;
            opacity: 0.9;
        }}
        
        .header .timestamp {{
            margin-top: 15px;
            font-size: 14px;
            opacity: 0.8;
        }}
        
        .graphs-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
            gap: 30px;
            margin-bottom: 40px;
        }}
        
        .graph-card {{
            background: white;
            border-radius: 20px;
            padding: 30px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
            transition: transform 0.3s, box-shadow 0.3s;
            cursor: pointer;
        }}
        
        .graph-card:hover {{
            transform: translateY(-10px);
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }}
        
        .card-icon {{
            font-size: 48px;
            margin-bottom: 20px;
        }}
        
        .card-content h3 {{
            font-size: 24px;
            color: #2d3748;
            margin-bottom: 10px;
        }}
        
        .card-content p {{
            color: #718096;
            line-height: 1.6;
            margin-bottom: 20px;
        }}
        
        .card-stats {{
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
            margin-bottom: 20px;
        }}
        
        .badge {{
            display: inline-block;
            padding: 6px 12px;
            background: #edf2f7;
            color: #4a5568;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
        }}
        
        .badge.urgent {{
            background: #fed7d7;
            color: #c53030;
        }}
        
        .card-link {{
            display: inline-block;
            color: #667eea;
            text-decoration: none;
            font-weight: 600;
            font-size: 16px;
            transition: color 0.2s;
        }}
        
        .card-link:hover {{
            color: #764ba2;
        }}
        
        .summary-section {{
            background: white;
            border-radius: 20px;
            padding: 40px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
            margin-bottom: 40px;
        }}
        
        .summary-section h2 {{
            font-size: 28px;
            color: #2d3748;
            margin-bottom: 30px;
            text-align: center;
        }}
        
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 25px;
        }}
        
        .summary-stat {{
            text-align: center;
            padding: 25px;
            background: #f7fafc;
            border-radius: 15px;
        }}
        
        .summary-stat .value {{
            font-size: 42px;
            font-weight: 700;
            color: #667eea;
            margin-bottom: 8px;
        }}
        
        .summary-stat .label {{
            font-size: 14px;
            color: #718096;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        
        .footer {{
            text-align: center;
            color: white;
            margin-top: 60px;
            opacity: 0.8;
            font-size: 14px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 MAILPAL Graph Dashboard</h1>
            <p>Comprehensive visualization of your email network and tasks</p>
            <div class="timestamp">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
        </div>
        
        <div class="summary-section">
            <h2>Overview</h2>
            <div class="summary-grid">
                <div class="summary-stat">
                    <div class="value">{len(graph_files)}</div>
                    <div class="label">Total Graphs</div>
                </div>
                <div class="summary-stat">
                    <div class="value">{sum(g.get('stats', {}).get('people_count', 0) for g in graph_files)}</div>
                    <div class="label">People Analyzed</div>
                </div>
                <div class="summary-stat">
                    <div class="value">{sum(g.get('stats', {}).get('task_count', 0) for g in graph_files)}</div>
                    <div class="label">Total Tasks</div>
                </div>
                <div class="summary-stat">
                    <div class="value">{sum(g.get('stats', {}).get('high_priority_count', 0) for g in graph_files)}</div>
                    <div class="label">High Priority</div>
                </div>
            </div>
        </div>
        
        <div class="graphs-grid">
            {graph_cards}
        </div>
        
        <div class="footer">
            Powered by MAILPAL Graph Generation Pipeline
        </div>
    </div>
</body>
</html>"""
        
        return html
    
    def export_composite_graph(self, graph: nx.DiGraph, title: str, 
                               description: str, filename: str) -> str:
        """
        Export a composite graph as HTML
        
        Args:
            graph: NetworkX graph
            title: Page title
            description: Description text
            filename: Output filename
            
        Returns:
            Path to exported file
        """
        from composite_graph import CompositeGraphGenerator
        
        # Generate stats
        comp_gen = CompositeGraphGenerator(None)
        comp_gen.builder = type('obj', (object,), {
            'nodes': [],
            'edges': [],
            'node_types': {},
            'edge_types': {}
        })()
        stats = comp_gen.get_network_stats(graph)
        
        # Generate Mermaid code
        mermaid = self.generate_composite_graph_mermaid(graph, title)
        
        # Generate HTML
        html = self.generate_html_page(mermaid, title, description, stats)
        
        # Save
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
        
        print(f"  ✅ Saved: {filepath}")
        
        return filepath