"""
enhanced_composite.py - Enhanced interactive composite graph visualizations
"""
import os
import json
from typing import Dict, List
import networkx as nx
from datetime import datetime


class EnhancedCompositeGenerator:
    """Generate enhanced interactive composite graphs"""
    
    def __init__(self, config: Dict, output_dir: str = "./output"):
        self.config = config
        self.output_dir = output_dir
        self.colors = config.get('flowchart', {}).get('colors', {})
        os.makedirs(output_dir, exist_ok=True)
    
    def _prepare_graph_data(self, graph: nx.DiGraph) -> Dict:
        """Prepare graph data for JavaScript"""
        nodes = []
        edges = []
        people = []
        tasks = []
        
        # Group nodes by person
        person_tasks = {}
        
        for node_id, data in graph.nodes(data=True):
            node_type = data.get('type')
            
            node_obj = {
                'id': node_id,
                'type': node_type,
                'label': data.get('label', node_id),
                'data': data
            }
            
            nodes.append(node_obj)
            
            if node_type == 'person':
                people.append({
                    'id': node_id,
                    'name': data.get('name', node_id),
                    'email': data.get('email', ''),
                    'role': data.get('role', ''),
                    'organization': data.get('organization', ''),
                })
                person_tasks[node_id] = []
            
            elif node_type == 'task':
                task_obj = {
                    'id': node_id,
                    'label': data.get('label', 'Task'),
                    'description': data.get('description', ''),
                    'status': data.get('status', 'unknown'),
                    'priority': data.get('priority', 'medium'),
                    'due_date': data.get('due_date', 'No deadline'),
                    'assigner': data.get('assigner', ''),
                    'assignee': data.get('assignee', ''),
                }
                tasks.append(task_obj)
                
                # Associate task with person
                assigner = data.get('assigner', '')
                assignee = data.get('assignee', '')
                
                if assigner and assigner in person_tasks:
                    person_tasks[assigner].append(task_obj)
                if assignee and assignee in person_tasks and assignee != assigner:
                    person_tasks[assignee].append(task_obj)
        
        # Process edges
        for source, target, data in graph.edges(data=True):
            edges.append({
                'source': source,
                'target': target,
                'type': data.get('edge_type', data.get('type', '')),
                'weight': data.get('weight', 1.0),
            })
        
        return {
            'nodes': nodes,
            'edges': edges,
            'people': people,
            'tasks': tasks,
            'person_tasks': person_tasks,
        }
    
    def generate_enhanced_html(self, graph: nx.DiGraph, stats: Dict, 
                              graph_builder=None) -> str:
        """Generate enhanced interactive HTML for composite graph"""
        
        graph_data = self._prepare_graph_data(graph)
        
        # Get list of available flowcharts
        flowcharts = []
        if os.path.exists(self.output_dir):
            for file in os.listdir(self.output_dir):
                if file.startswith('person_') and file.endswith('_flowchart.html'):
                    flowcharts.append(file)
        
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MAILPAL - Interactive Task Network</title>
    <script src="https://d3js.org/d3.v7.min.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', Arial, sans-serif;
            background: #f5f7fa;
            overflow: hidden;
        }}
        
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px 30px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        
        .header h1 {{
            font-size: 24px;
            font-weight: 700;
        }}
        
        .header-actions {{
            display: flex;
            gap: 10px;
        }}
        
        .btn {{
            background: white;
            color: #667eea;
            border: none;
            padding: 10px 20px;
            border-radius: 8px;
            cursor: pointer;
            font-weight: 600;
            transition: all 0.2s;
        }}
        
        .btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0,0,0,0.2);
        }}
        
        .btn-secondary {{
            background: rgba(255,255,255,0.2);
            color: white;
        }}
        
        .container {{
            display: flex;
            height: calc(100vh - 70px);
        }}
        
        .sidebar {{
            width: 300px;
            background: white;
            border-right: 1px solid #e1e8ed;
            overflow-y: auto;
            flex-shrink: 0;
        }}
        
        .sidebar-header {{
            padding: 20px;
            background: #f8f9fa;
            border-bottom: 1px solid #e1e8ed;
            position: sticky;
            top: 0;
            z-index: 10;
        }}
        
        .sidebar-header h2 {{
            font-size: 16px;
            color: #2d3748;
            margin-bottom: 10px;
        }}
        
        .search-box {{
            width: 100%;
            padding: 10px;
            border: 2px solid #e1e8ed;
            border-radius: 8px;
            font-size: 14px;
        }}
        
        .search-box:focus {{
            outline: none;
            border-color: #667eea;
        }}
        
        .accordion {{
            list-style: none;
        }}
        
        .accordion-item {{
            border-bottom: 1px solid #e1e8ed;
        }}
        
        .accordion-header {{
            padding: 15px 20px;
            cursor: pointer;
            display: flex;
            justify-content: space-between;
            align-items: center;
            transition: background 0.2s;
            user-select: none;
        }}
        
        .accordion-header:hover {{
            background: #f8f9fa;
        }}
        
        .accordion-header.active {{
            background: #eef2ff;
            color: #667eea;
            font-weight: 600;
        }}
        
        .accordion-title {{
            display: flex;
            align-items: center;
            gap: 10px;
            flex: 1;
        }}
        
        .person-icon {{
            width: 32px;
            height: 32px;
            border-radius: 50%;
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 600;
            font-size: 14px;
        }}
        
        .accordion-info {{
            flex: 1;
        }}
        
        .person-name {{
            font-size: 14px;
            font-weight: 600;
            color: #2d3748;
        }}
        
        .person-email {{
            font-size: 12px;
            color: #718096;
        }}
        
        .accordion-toggle {{
            transition: transform 0.3s;
        }}
        
        .accordion-toggle.open {{
            transform: rotate(180deg);
        }}
        
        .accordion-content {{
            max-height: 0;
            overflow: hidden;
            transition: max-height 0.3s ease;
            background: #f8f9fa;
        }}
        
        .accordion-content.show {{
            max-height: 1000px;
        }}
        
        .task-list {{
            padding: 10px 20px 20px 20px;
        }}
        
        .task-item {{
            background: white;
            padding: 12px;
            margin-bottom: 8px;
            border-radius: 8px;
            border-left: 4px solid #cbd5e0;
            cursor: pointer;
            transition: all 0.2s;
        }}
        
        .task-item:hover {{
            transform: translateX(5px);
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        
        .task-item.high {{
            border-left-color: {self.colors.get('high_priority', '#ff6b6b')};
        }}
        
        .task-item.medium {{
            border-left-color: {self.colors.get('medium_priority', '#ffd93d')};
        }}
        
        .task-item.low {{
            border-left-color: {self.colors.get('low_priority', '#51cf66')};
        }}
        
        .task-title {{
            font-size: 13px;
            color: #2d3748;
            margin-bottom: 5px;
            font-weight: 500;
        }}
        
        .task-meta {{
            display: flex;
            gap: 10px;
            font-size: 11px;
            color: #718096;
        }}
        
        .badge {{
            background: #edf2f7;
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 10px;
            font-weight: 600;
            text-transform: uppercase;
        }}
        
        .badge.high {{
            background: #fed7d7;
            color: #c53030;
        }}
        
        .badge.medium {{
            background: #feebc8;
            color: #c05621;
        }}
        
        .badge.low {{
            background: #c6f6d5;
            color: #22543d;
        }}
        
        .main-content {{
            flex: 1;
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }}
        
        .tabs {{
            background: white;
            border-bottom: 2px solid #e1e8ed;
            display: flex;
            padding: 0 20px;
        }}
        
        .tab {{
            padding: 15px 25px;
            cursor: pointer;
            border-bottom: 3px solid transparent;
            transition: all 0.2s;
            font-weight: 600;
            color: #718096;
        }}
        
        .tab:hover {{
            color: #2d3748;
        }}
        
        .tab.active {{
            color: #667eea;
            border-bottom-color: #667eea;
        }}
        
        .tab-content {{
            flex: 1;
            overflow: hidden;
            position: relative;
        }}
        
        .tab-pane {{
            display: none;
            height: 100%;
            width: 100%;
        }}
        
        .tab-pane.active {{
            display: block;
        }}
        
        #graph-container {{
            width: 100%;
            height: 100%;
            background: white;
            position: relative;
        }}
        
        #graph-svg {{
            width: 100%;
            height: 100%;
        }}
        
        .tooltip {{
            position: absolute;
            background: white;
            padding: 15px;
            border-radius: 8px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.2);
            pointer-events: none;
            z-index: 1000;
            max-width: 300px;
            display: none;
        }}
        
        .tooltip.show {{
            display: block;
        }}
        
        .tooltip-title {{
            font-weight: 600;
            font-size: 14px;
            margin-bottom: 8px;
            color: #2d3748;
        }}
        
        .tooltip-content {{
            font-size: 12px;
            color: #718096;
            line-height: 1.6;
        }}
        
        .tooltip-row {{
            display: flex;
            justify-content: space-between;
            margin-bottom: 5px;
        }}
        
        .tooltip-label {{
            font-weight: 600;
            color: #4a5568;
        }}
        
        #task-panel {{
            padding: 20px;
            overflow-y: auto;
        }}
        
        .panel-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
        }}
        
        .panel-header h2 {{
            font-size: 20px;
            color: #2d3748;
        }}
        
        .filter-controls {{
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }}
        
        .filter-btn {{
            padding: 8px 16px;
            border: 2px solid #e1e8ed;
            background: white;
            border-radius: 8px;
            cursor: pointer;
            font-size: 13px;
            font-weight: 600;
            transition: all 0.2s;
        }}
        
        .filter-btn:hover {{
            border-color: #667eea;
        }}
        
        .filter-btn.active {{
            background: #667eea;
            color: white;
            border-color: #667eea;
        }}
        
        .stats-bar {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }}
        
        .stat-card {{
            background: white;
            padding: 15px;
            border-radius: 10px;
            border: 2px solid #e1e8ed;
            text-align: center;
        }}
        
        .stat-value {{
            font-size: 28px;
            font-weight: 700;
            color: #667eea;
            margin-bottom: 5px;
        }}
        
        .stat-label {{
            font-size: 12px;
            color: #718096;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}
        
        .task-table {{
            background: white;
            border-radius: 10px;
            overflow: hidden;
            border: 2px solid #e1e8ed;
        }}
        
        .task-table-header {{
            background: #f8f9fa;
            padding: 15px;
            font-weight: 600;
            font-size: 13px;
            color: #2d3748;
            display: grid;
            grid-template-columns: 3fr 1fr 1fr 1fr 1fr;
            gap: 10px;
            border-bottom: 2px solid #e1e8ed;
        }}
        
        .task-table-row {{
            padding: 15px;
            display: grid;
            grid-template-columns: 3fr 1fr 1fr 1fr 1fr;
            gap: 10px;
            align-items: center;
            border-bottom: 1px solid #e1e8ed;
            cursor: pointer;
            transition: background 0.2s;
        }}
        
        .task-table-row:hover {{
            background: #f8f9fa;
        }}
        
        .task-table-row:last-child {{
            border-bottom: none;
        }}
        
        .task-description {{
            font-size: 13px;
            color: #2d3748;
        }}
        
        .task-priority {{
            text-align: center;
        }}
        
        .task-status {{
            text-align: center;
        }}
        
        .task-date {{
            font-size: 12px;
            color: #718096;
            text-align: center;
        }}
        
        .task-person {{
            font-size: 12px;
            color: #718096;
            text-align: center;
        }}
        
        .flowchart-list {{
            padding: 20px;
            overflow-y: auto;
        }}
        
        .flowchart-item {{
            background: white;
            padding: 20px;
            margin-bottom: 15px;
            border-radius: 10px;
            border: 2px solid #e1e8ed;
            cursor: pointer;
            transition: all 0.2s;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        
        .flowchart-item:hover {{
            border-color: #667eea;
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        }}
        
        .flowchart-info {{
            flex: 1;
        }}
        
        .flowchart-name {{
            font-size: 16px;
            font-weight: 600;
            color: #2d3748;
            margin-bottom: 5px;
        }}
        
        .flowchart-email {{
            font-size: 13px;
            color: #718096;
        }}
        
        .flowchart-icon {{
            font-size: 24px;
        }}
        
        .node {{
            cursor: pointer;
        }}
        
        .node circle {{
            transition: all 0.2s;
        }}
        
        .node:hover circle {{
            stroke-width: 3px;
        }}
        
        .node text {{
            pointer-events: none;
            user-select: none;
        }}
        
        .link {{
            fill: none;
            stroke: #cbd5e0;
            stroke-width: 2px;
            marker-end: url(#arrowhead);
        }}
        
        .link.highlighted {{
            stroke: #667eea;
            stroke-width: 3px;
        }}
        
        .controls {{
            position: absolute;
            bottom: 20px;
            left: 20px;
            display: flex;
            gap: 10px;
            background: white;
            padding: 10px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        
        .control-btn {{
            width: 36px;
            height: 36px;
            border: 2px solid #e1e8ed;
            background: white;
            border-radius: 6px;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: 600;
            transition: all 0.2s;
        }}
        
        .control-btn:hover {{
            border-color: #667eea;
            color: #667eea;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>📊 MAILPAL - Interactive Task Network</h1>
        <div class="header-actions">
            <button class="btn btn-secondary" onclick="window.location.href='index.html'">← Dashboard</button>
        </div>
    </div>
    
    <div class="container">
        <!-- Left Sidebar: People Navigator -->
        <div class="sidebar">
            <div class="sidebar-header">
                <h2>👥 People</h2>
                <input type="text" class="search-box" id="search-people" placeholder="Search people...">
            </div>
            <ul class="accordion" id="people-accordion">
                <!-- Populated by JavaScript -->
            </ul>
        </div>
        
        <!-- Main Content Area -->
        <div class="main-content">
            <div class="tabs">
                <div class="tab active" data-tab="graph">📊 Network Graph</div>
                <div class="tab" data-tab="tasks">📋 All Tasks</div>
                <div class="tab" data-tab="flowcharts">🔍 Person Views</div>
            </div>
            
            <div class="tab-content">
                <!-- Graph View -->
                <div class="tab-pane active" id="graph-pane">
                    <div id="graph-container">
                        <svg id="graph-svg"></svg>
                        <div class="controls">
                            <button class="control-btn" onclick="zoomIn()" title="Zoom In">+</button>
                            <button class="control-btn" onclick="zoomOut()" title="Zoom Out">−</button>
                            <button class="control-btn" onclick="resetZoom()" title="Reset">⟲</button>
                        </div>
                    </div>
                    <div class="tooltip" id="tooltip">
                        <div class="tooltip-title"></div>
                        <div class="tooltip-content"></div>
                    </div>
                </div>
                
                <!-- Tasks View -->
                <div class="tab-pane" id="tasks-pane">
                    <div id="task-panel">
                        <div class="panel-header">
                            <h2>All Tasks</h2>
                            <select id="sort-tasks" class="filter-btn">
                                <option value="priority">Sort by Priority</option>
                                <option value="date">Sort by Due Date</option>
                                <option value="person">Sort by Person</option>
                                <option value="status">Sort by Status</option>
                            </select>
                        </div>
                        
                        <div class="filter-controls">
                            <button class="filter-btn active" data-filter="all">All</button>
                            <button class="filter-btn" data-filter="high">High Priority</button>
                            <button class="filter-btn" data-filter="medium">Medium Priority</button>
                            <button class="filter-btn" data-filter="low">Low Priority</button>
                            <button class="filter-btn" data-filter="open">Open</button>
                            <button class="filter-btn" data-filter="completed">Completed</button>
                        </div>
                        
                        <div class="stats-bar">
                            <div class="stat-card">
                                <div class="stat-value" id="total-tasks">0</div>
                                <div class="stat-label">Total Tasks</div>
                            </div>
                            <div class="stat-card">
                                <div class="stat-value" id="open-tasks">0</div>
                                <div class="stat-label">Open</div>
                            </div>
                            <div class="stat-card">
                                <div class="stat-value" id="high-priority-tasks">0</div>
                                <div class="stat-label">High Priority</div>
                            </div>
                            <div class="stat-card">
                                <div class="stat-value" id="overdue-tasks">0</div>
                                <div class="stat-label">Overdue</div>
                            </div>
                        </div>
                        
                        <div class="task-table">
                            <div class="task-table-header">
                                <div>Task</div>
                                <div>Priority</div>
                                <div>Status</div>
                                <div>Due Date</div>
                                <div>Assigned To</div>
                            </div>
                            <div id="tasks-list">
                                <!-- Populated by JavaScript -->
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- Flowcharts View -->
                <div class="tab-pane" id="flowcharts-pane">
                    <div class="flowchart-list" id="flowcharts-list">
                        <!-- Populated by JavaScript -->
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        // Graph data
        const graphData = {json.dumps(graph_data, indent=2)};
        const flowcharts = {json.dumps(flowcharts, indent=2)};
        
        // State
        let currentFilter = 'all';
        let currentSort = 'priority';
        let selectedPerson = null;
        
        // Initialize the application
        function init() {{
            renderPeopleAccordion();
            renderGraph();
            renderTasksView();
            renderFlowchartsView();
            setupTabs();
            setupSearch();
            setupFilters();
        }}
        
        // Render people accordion
        function renderPeopleAccordion() {{
            const accordion = document.getElementById('people-accordion');
            accordion.innerHTML = '';
            
            graphData.people.forEach((person, index) => {{
                const initial = person.name.charAt(0).toUpperCase();
                const tasks = graphData.person_tasks[person.id] || [];
                
                const li = document.createElement('li');
                li.className = 'accordion-item';
                li.innerHTML = `
                    <div class="accordion-header" data-person="${{person.id}}">
                        <div class="accordion-title">
                            <div class="person-icon">${{initial}}</div>
                            <div class="accordion-info">
                                <div class="person-name">${{person.name}}</div>
                                <div class="person-email">${{person.email}}</div>
                            </div>
                        </div>
                        <div class="accordion-toggle">▼</div>
                    </div>
                    <div class="accordion-content">
                        <div class="task-list">
                            ${{tasks.length === 0 ? '<p style="color: #718096; font-size: 13px;">No tasks</p>' : ''}}
                            ${{tasks.map(task => `
                                <div class="task-item ${{task.priority}}" data-task="${{task.id}}">
                                    <div class="task-title">${{task.label}}</div>
                                    <div class="task-meta">
                                        <span class="badge ${{task.priority}}">${{task.priority}}</span>
                                        <span>${{task.status}}</span>
                                        ${{task.due_date !== 'No deadline' ? `<span>📅 ${{task.due_date.split('T')[0]}}</span>` : ''}}
                                    </div>
                                </div>
                            `).join('')}}
                        </div>
                    </div>
                `;
                
                accordion.appendChild(li);
            }});
            
            // Add click handlers
            document.querySelectorAll('.accordion-header').forEach(header => {{
                header.addEventListener('click', function() {{
                    const personId = this.dataset.person;
                    toggleAccordion(this);
                    highlightPerson(personId);
                }});
            }});
            
            // Add task click handlers
            document.querySelectorAll('.task-item').forEach(item => {{
                item.addEventListener('click', function(e) {{
                    e.stopPropagation();
                    const taskId = this.dataset.task;
                    showTaskDetails(taskId);
                }});
            }});
        }}
        
        // Toggle accordion
        function toggleAccordion(header) {{
            const content = header.nextElementSibling;
            const toggle = header.querySelector('.accordion-toggle');
            const isOpen = content.classList.contains('show');
            
            // Close all others
            document.querySelectorAll('.accordion-content').forEach(c => {{
                c.classList.remove('show');
            }});
            document.querySelectorAll('.accordion-toggle').forEach(t => {{
                t.classList.remove('open');
            }});
            document.querySelectorAll('.accordion-header').forEach(h => {{
                h.classList.remove('active');
            }});
            
            // Toggle current
            if (!isOpen) {{
                content.classList.add('show');
                toggle.classList.add('open');
                header.classList.add('active');
            }}
        }}
        
        // Highlight person in graph
        function highlightPerson(personId) {{
            selectedPerson = personId;
            
            // Reset all nodes
            d3.selectAll('.node').attr('opacity', 0.3);
            d3.selectAll('.link').attr('opacity', 0.1);
            
            // Highlight selected person and related nodes
            const relatedNodes = new Set([personId]);
            
            graphData.edges.forEach(edge => {{
                if (edge.source === personId || edge.target === personId) {{
                    relatedNodes.add(edge.source);
                    relatedNodes.add(edge.target);
                    
                    // Highlight edge
                    d3.selectAll('.link')
                        .filter(d => d.source.id === edge.source && d.target.id === edge.target)
                        .attr('opacity', 1)
                        .classed('highlighted', true);
                }}
            }});
            
            // Highlight nodes
            d3.selectAll('.node')
                .filter(d => relatedNodes.has(d.id))
                .attr('opacity', 1);
        }}
        
        // Render graph using D3
        function renderGraph() {{
            const container = document.getElementById('graph-container');
            const svg = d3.select('#graph-svg');
            const width = container.clientWidth;
            const height = container.clientHeight;
            
            svg.attr('viewBox', [0, 0, width, height]);
            
            // Clear existing
            svg.selectAll('*').remove();
            
            // Define arrow marker
            svg.append('defs').append('marker')
                .attr('id', 'arrowhead')
                .attr('viewBox', '-10 -5 10 10')
                .attr('refX', 20)
                .attr('refY', 0)
                .attr('markerWidth', 6)
                .attr('markerHeight', 6)
                .attr('orient', 'auto')
                .append('path')
                .attr('d', 'M-10,-5L0,0L-10,5')
                .attr('fill', '#cbd5e0');
            
            // Create force simulation
            const simulation = d3.forceSimulation(graphData.nodes)
                .force('link', d3.forceLink(graphData.edges)
                    .id(d => d.id)
                    .distance(150))
                .force('charge', d3.forceManyBody().strength(-300))
                .force('center', d3.forceCenter(width / 2, height / 2))
                .force('collision', d3.forceCollide().radius(40));
            
            // Create container group for zoom
            const g = svg.append('g');
            
            // Add zoom behavior
            const zoom = d3.zoom()
                .scaleExtent([0.1, 4])
                .on('zoom', (event) => {{
                    g.attr('transform', event.transform);
                }});
            
            svg.call(zoom);
            
            // Store zoom for controls
            window.graphZoom = zoom;
            window.graphSvg = svg;
            
            // Draw links
            const link = g.append('g')
                .selectAll('path')
                .data(graphData.edges)
                .join('path')
                .attr('class', 'link');
            
            // Draw nodes
            const node = g.append('g')
                .selectAll('g')
                .data(graphData.nodes)
                .join('g')
                .attr('class', 'node')
                .call(drag(simulation));
            
            // Add circles
            node.append('circle')
                .attr('r', d => d.type === 'person' ? 25 : 15)
                .attr('fill', d => {{
                    if (d.type === 'person') return '#4299e1';
                    const priority = d.data.priority;
                    if (priority === 'high') return '{self.colors.get('high_priority', '#ff6b6b')}';
                    if (priority === 'medium') return '{self.colors.get('medium_priority', '#ffd93d')}';
                    return '{self.colors.get('low_priority', '#51cf66')}';
                }})
                .attr('stroke', d => d.type === 'person' ? '#2b6cb0' : '#fff')
                .attr('stroke-width', 2);
            
            // Add labels
            node.append('text')
                .text(d => {{
                    if (d.type === 'person') {{
                        return d.data.name.split(' ').map(n => n[0]).join('');
                    }}
                    return d.label.substring(0, 15) + '...';
                }})
                .attr('text-anchor', 'middle')
                .attr('dy', d => d.type === 'person' ? 5 : 40)
                .attr('font-size', d => d.type === 'person' ? '12px' : '10px')
                .attr('fill', d => d.type === 'person' ? '#fff' : '#2d3748')
                .attr('font-weight', 'bold');
            
            // Add hover events
            node.on('mouseenter', function(event, d) {{
                showTooltip(event, d);
                d3.select(this).select('circle').attr('stroke-width', 4);
            }})
            .on('mouseleave', function() {{
                hideTooltip();
                d3.select(this).select('circle').attr('stroke-width', 2);
            }})
            .on('click', function(event, d) {{
                if (d.type === 'person') {{
                    highlightPerson(d.id);
                    // Scroll to person in sidebar
                    const header = document.querySelector(`[data-person="${{d.id}}"]`);
                    if (header) {{
                        header.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
                        toggleAccordion(header);
                    }}
                }}
            }});
            
            // Update positions on tick
            simulation.on('tick', () => {{
                link.attr('d', d => {{
                    const dx = d.target.x - d.source.x;
                    const dy = d.target.y - d.source.y;
                    const dr = Math.sqrt(dx * dx + dy * dy);
                    return `M${{d.source.x}},${{d.source.y}}L${{d.target.x}},${{d.target.y}}`;
                }});
                
                node.attr('transform', d => `translate(${{d.x}},${{d.y}})`);
            }});
            
            // Drag behavior
            function drag(simulation) {{
                function dragstarted(event, d) {{
                    if (!event.active) simulation.alphaTarget(0.3).restart();
                    d.fx = d.x;
                    d.fy = d.y;
                }}
                
                function dragged(event, d) {{
                    d.fx = event.x;
                    d.fy = event.y;
                }}
                
                function dragended(event, d) {{
                    if (!event.active) simulation.alphaTarget(0);
                    d.fx = null;
                    d.fy = null;
                }}
                
                return d3.drag()
                    .on('start', dragstarted)
                    .on('drag', dragged)
                    .on('end', dragended);
            }}
        }}
        
        // Show tooltip
        function showTooltip(event, d) {{
            const tooltip = document.getElementById('tooltip');
            const title = tooltip.querySelector('.tooltip-title');
            const content = tooltip.querySelector('.tooltip-content');
            
            if (d.type === 'person') {{
                title.textContent = d.data.name;
                content.innerHTML = `
                    <div class="tooltip-row">
                        <span class="tooltip-label">Email:</span>
                        <span>${{d.data.email || 'N/A'}}</span>
                    </div>
                    <div class="tooltip-row">
                        <span class="tooltip-label">Role:</span>
                        <span>${{d.data.role || 'N/A'}}</span>
                    </div>
                `;
            }} else if (d.type === 'task') {{
                title.textContent = d.label;
                content.innerHTML = `
                    <div class="tooltip-row">
                        <span class="tooltip-label">Status:</span>
                        <span>${{d.data.status}}</span>
                    </div>
                    <div class="tooltip-row">
                        <span class="tooltip-label">Priority:</span>
                        <span class="badge ${{d.data.priority}}">${{d.data.priority}}</span>
                    </div>
                    <div class="tooltip-row">
                        <span class="tooltip-label">Due:</span>
                        <span>${{d.data.due_date !== 'No deadline' ? d.data.due_date.split('T')[0] : 'No deadline'}}</span>
                    </div>
                    ${{d.data.description ? `<div style="margin-top: 10px; padding-top: 10px; border-top: 1px solid #e1e8ed;"><strong>Description:</strong><br>${{d.data.description}}</div>` : ''}}
                `;
            }}
            
            tooltip.style.left = (event.pageX + 15) + 'px';
            tooltip.style.top = (event.pageY + 15) + 'px';
            tooltip.classList.add('show');
        }}
        
        // Hide tooltip
        function hideTooltip() {{
            document.getElementById('tooltip').classList.remove('show');
        }}
        
        // Zoom controls
        function zoomIn() {{
            window.graphSvg.transition().call(window.graphZoom.scaleBy, 1.3);
        }}
        
        function zoomOut() {{
            window.graphSvg.transition().call(window.graphZoom.scaleBy, 0.7);
        }}
        
        function resetZoom() {{
            window.graphSvg.transition().call(window.graphZoom.transform, d3.zoomIdentity);
            
            // Reset highlights
            d3.selectAll('.node').attr('opacity', 1);
            d3.selectAll('.link').attr('opacity', 1).classed('highlighted', false);
            selectedPerson = null;
        }}
        
        // Render tasks view
        function renderTasksView() {{
            updateTaskStats();
            renderTasksList();
        }}
        
        // Update task statistics
        function updateTaskStats() {{
            const tasks = graphData.tasks;
            document.getElementById('total-tasks').textContent = tasks.length;
            document.getElementById('open-tasks').textContent = tasks.filter(t => t.status === 'open').length;
            document.getElementById('high-priority-tasks').textContent = tasks.filter(t => t.priority === 'high').length;
            
            // Calculate overdue
            const now = new Date();
            const overdue = tasks.filter(t => {{
                if (t.due_date === 'No deadline' || t.status !== 'open') return false;
                const dueDate = new Date(t.due_date);
                return dueDate < now;
            }}).length;
            document.getElementById('overdue-tasks').textContent = overdue;
        }}
        
        // Render tasks list
        function renderTasksList() {{
            const tasksList = document.getElementById('tasks-list');
            let tasks = [...graphData.tasks];
            
            // Apply filters
            if (currentFilter !== 'all') {{
                if (currentFilter === 'high' || currentFilter === 'medium' || currentFilter === 'low') {{
                    tasks = tasks.filter(t => t.priority === currentFilter);
                }} else {{
                    tasks = tasks.filter(t => t.status === currentFilter);
                }}
            }}
            
            // Apply sorting
            tasks = sortTasks(tasks, currentSort);
            
            tasksList.innerHTML = tasks.map(task => {{
                const personName = getPersonName(task.assigner) || getPersonName(task.assignee) || 'Unassigned';
                const dueDate = task.due_date !== 'No deadline' ? task.due_date.split('T')[0] : 'No deadline';
                
                return `
                    <div class="task-table-row" data-task="${{task.id}}">
                        <div class="task-description">${{task.label}}</div>
                        <div class="task-priority">
                            <span class="badge ${{task.priority}}">${{task.priority}}</span>
                        </div>
                        <div class="task-status">${{task.status}}</div>
                        <div class="task-date">${{dueDate}}</div>
                        <div class="task-person">${{personName}}</div>
                    </div>
                `;
            }}).join('');
            
            // Add click handlers
            document.querySelectorAll('.task-table-row').forEach(row => {{
                row.addEventListener('click', function() {{
                    const taskId = this.dataset.task;
                    showTaskDetails(taskId);
                }});
            }});
        }}
        
        // Sort tasks
        function sortTasks(tasks, sortBy) {{
            return tasks.sort((a, b) => {{
                if (sortBy === 'priority') {{
                    const priorityOrder = {{ high: 0, medium: 1, low: 2 }};
                    return priorityOrder[a.priority] - priorityOrder[b.priority];
                }} else if (sortBy === 'date') {{
                    if (a.due_date === 'No deadline') return 1;
                    if (b.due_date === 'No deadline') return -1;
                    return new Date(a.due_date) - new Date(b.due_date);
                }} else if (sortBy === 'person') {{
                    const nameA = getPersonName(a.assigner) || '';
                    const nameB = getPersonName(b.assigner) || '';
                    return nameA.localeCompare(nameB);
                }} else if (sortBy === 'status') {{
                    return a.status.localeCompare(b.status);
                }}
                return 0;
            }});
        }}
        
        // Get person name by ID
        function getPersonName(personId) {{
            const person = graphData.people.find(p => p.id === personId);
            return person ? person.name : null;
        }}
        
        // Show task details
        function showTaskDetails(taskId) {{
            const task = graphData.tasks.find(t => t.id === taskId);
            if (!task) return;
            
            alert(`Task: ${{task.label}}\\n\\nDescription: ${{task.description}}\\n\\nStatus: ${{task.status}}\\nPriority: ${{task.priority}}\\nDue Date: ${{task.due_date}}`);
        }}
        
        // Render flowcharts view
        function renderFlowchartsView() {{
            const list = document.getElementById('flowcharts-list');
            
            if (flowcharts.length === 0) {{
                list.innerHTML = '<p style="text-align: center; color: #718096; padding: 40px;">No individual flowcharts available.</p>';
                return;
            }}
            
            list.innerHTML = flowcharts.map(filename => {{
                // Extract person info from filename
                const match = filename.match(/person_(.+)_flowchart\\.html/);
                if (!match) return '';
                
                const personKey = match[1];
                const person = graphData.people.find(p => p.id.includes(personKey));
                const name = person ? person.name : personKey.replace(/_/g, ' ');
                const email = person ? person.email : '';
                
                return `
                    <div class="flowchart-item" onclick="window.open('${{filename}}', '_blank')">
                        <div class="flowchart-info">
                            <div class="flowchart-name">${{name}}</div>
                            <div class="flowchart-email">${{email}}</div>
                        </div>
                        <div class="flowchart-icon">→</div>
                    </div>
                `;
            }}).join('');
        }}
        
        // Setup tabs
        function setupTabs() {{
            document.querySelectorAll('.tab').forEach(tab => {{
                tab.addEventListener('click', function() {{
                    const tabName = this.dataset.tab;
                    
                    // Update active tab
                    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
                    this.classList.add('active');
                    
                    // Update active pane
                    document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
                    document.getElementById(tabName + '-pane').classList.add('active');
                }});
            }});
        }}
        
        // Setup search
        function setupSearch() {{
            document.getElementById('search-people').addEventListener('input', function(e) {{
                const query = e.target.value.toLowerCase();
                
                document.querySelectorAll('.accordion-item').forEach(item => {{
                    const header = item.querySelector('.accordion-header');
                    const name = header.querySelector('.person-name').textContent.toLowerCase();
                    const email = header.querySelector('.person-email').textContent.toLowerCase();
                    
                    if (name.includes(query) || email.includes(query)) {{
                        item.style.display = '';
                    }} else {{
                        item.style.display = 'none';
                    }}
                }});
            }});
        }}
        
        // Setup filters
        function setupFilters() {{
            document.querySelectorAll('.filter-btn[data-filter]').forEach(btn => {{
                btn.addEventListener('click', function() {{
                    currentFilter = this.dataset.filter;
                    
                    document.querySelectorAll('.filter-btn[data-filter]').forEach(b => b.classList.remove('active'));
                    this.classList.add('active');
                    
                    renderTasksList();
                }});
            }});
            
            document.getElementById('sort-tasks').addEventListener('change', function() {{
                currentSort = this.value;
                renderTasksList();
            }});
        }}
        
        // Initialize on load
        window.addEventListener('load', init);
        window.addEventListener('resize', () => {{
            renderGraph();
        }});
    </script>
</body>
</html>"""
        
        return html
    
    def save_enhanced_composite(self, graph: nx.DiGraph, stats: Dict, 
                                graph_builder=None, filename: str = "composite_full_network_enhanced.html") -> str:
        """Save enhanced composite graph"""
        html = self.generate_enhanced_html(graph, stats, graph_builder)
        
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
        
        return filepath


