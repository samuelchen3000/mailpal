"""
main.py - Main orchestration script for the graph pipeline

Usage:
    python main.py --person "person_sarah.chen_at_sweethavenbakery.com"
    python main.py --all
    python main.py --composite  (NEW: Generate composite views)
"""
import argparse
import sys
from typing import List

from parser import GraphDataParser
from graph_builder import GraphBuilder
from llm import LLMClient, TaskGenerator
from flowchart import FlowchartGenerator
from composite_graph import CompositeGraphGenerator
from html_generator import HTMLGenerator
from enhanced_composite import EnhancedCompositeGenerator
from utils import load_config, setup_logging, print_banner, print_summary


def generate_composite_views(config: dict, builder: GraphBuilder, 
                             html_gen: HTMLGenerator) -> List[str]:
    """
    Generate composite graph views
    
    Args:
        config: Configuration dictionary
        builder: Graph builder instance
        html_gen: HTML generator instance
        
    Returns:
        List of generated file paths
    """
    print("\n" + "="*60)
    print("GENERATING COMPOSITE GRAPHS")
    print("="*60)
    
    comp_gen = CompositeGraphGenerator(builder)
    output_files = []
    graph_metadata = []
    
    # 1. Full Task Network
    print("\n📊 Creating full task network...")
    full_network = comp_gen.create_full_task_network()
    stats = comp_gen.get_network_stats(full_network)
    
    mermaid = html_gen.generate_composite_graph_mermaid(
        full_network, 
        "Complete Task Network"
    )
    html = html_gen.generate_html_page(
        mermaid,
        "Complete Task Network",
        "Overview of all people, tasks, and their relationships across the organization",
        stats
    )
    
    filepath = html_gen.output_dir + "/composite_full_network.html"
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(html)
    output_files.append(filepath)
    print(f"  ✅ Saved: {filepath}")
    
    # 1b. Enhanced Interactive Full Task Network
    print("\n🎯 Creating enhanced interactive task network...")
    enhanced_gen = EnhancedCompositeGenerator(config, html_gen.output_dir)
    enhanced_filepath = enhanced_gen.save_enhanced_composite(
        full_network, 
        stats, 
        builder,
        "composite_full_network_enhanced.html"
    )
    output_files.append(enhanced_filepath)
    print(f"  ✅ Saved: {enhanced_filepath}")
    
    graph_metadata.append({
        'icon': '🌐',
        'title': 'Complete Task Network',
        'description': 'Full view of all people, tasks, and relationships',
        'filename': 'composite_full_network.html',
        'stats': stats
    })
    
    graph_metadata.append({
        'icon': '🎯',
        'title': 'Interactive Task Network',
        'description': 'Enhanced interactive view with accordion navigation and task filtering',
        'filename': 'composite_full_network_enhanced.html',
        'stats': stats
    })
    
    # 2. Team Collaboration Network
    print("\n👥 Creating team collaboration network...")
    collab_network = comp_gen.create_team_collaboration_network()
    stats = comp_gen.get_network_stats(collab_network)
    
    mermaid = html_gen.generate_team_collaboration_mermaid(collab_network)
    html = html_gen.generate_html_page(
        mermaid,
        "Team Collaboration Network",
        "How team members work together and share tasks",
        stats
    )
    
    filepath = html_gen.output_dir + "/composite_team_collaboration.html"
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(html)
    output_files.append(filepath)
    print(f"  ✅ Saved: {filepath}")
    
    graph_metadata.append({
        'icon': '🤝',
        'title': 'Team Collaboration',
        'description': 'Collaboration patterns and shared work between team members',
        'filename': 'composite_team_collaboration.html',
        'stats': stats
    })
    
    # 3. High Priority Network
    print("\n🚨 Creating high-priority task network...")
    priority_network = comp_gen.create_priority_network()
    
    if priority_network.number_of_nodes() > 0:
        stats = comp_gen.get_network_stats(priority_network)
        
        mermaid = html_gen.generate_priority_network_mermaid(priority_network)
        html = html_gen.generate_html_page(
            mermaid,
            "High Priority Tasks",
            "Critical tasks that need immediate attention",
            stats
        )
        
        filepath = html_gen.output_dir + "/composite_high_priority.html"
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
        output_files.append(filepath)
        print(f"  ✅ Saved: {filepath}")
        
        graph_metadata.append({
            'icon': '🔴',
            'title': 'High Priority Tasks',
            'description': 'Urgent tasks and critical dependencies',
            'filename': 'composite_high_priority.html',
            'stats': stats
        })
    else:
        print("  ℹ️  No high priority tasks found")
    
    # 4. Upcoming Deadlines Network
    print("\n⏰ Creating deadline network...")
    deadline_network = comp_gen.create_deadline_network(days_ahead=7)
    
    if deadline_network.number_of_nodes() > 0:
        stats = comp_gen.get_network_stats(deadline_network)
        
        mermaid = html_gen.generate_composite_graph_mermaid(
            deadline_network,
            "Upcoming Deadlines (Next 7 Days)"
        )
        html = html_gen.generate_html_page(
            mermaid,
            "Upcoming Deadlines",
            "Tasks due within the next 7 days",
            stats
        )
        
        filepath = html_gen.output_dir + "/composite_deadlines.html"
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
        output_files.append(filepath)
        print(f"  ✅ Saved: {filepath}")
        
        graph_metadata.append({
            'icon': '⏰',
            'title': 'Upcoming Deadlines',
            'description': 'Tasks due within the next 7 days',
            'filename': 'composite_deadlines.html',
            'stats': stats
        })
    else:
        print("  ℹ️  No upcoming deadlines in next 7 days")
    
    # 5. Critical People Analysis
    print("\n⭐ Identifying critical people...")
    critical_people = comp_gen.identify_critical_people(full_network, top_n=5)
    
    if critical_people:
        print("  Top 5 Critical People:")
        for person_id, score in critical_people:
            person_name = builder.get_person_info(person_id).get('name', person_id)
            print(f"    - {person_name}: {score:.3f}")
    
    # 6. Bottleneck Tasks
    print("\n🚧 Identifying bottleneck tasks...")
    bottlenecks = comp_gen.identify_bottleneck_tasks(full_network, top_n=5)
    
    if bottlenecks:
        print("  Top 5 Bottleneck Tasks:")
        for task_id, blocked_count in bottlenecks:
            task_label = full_network.nodes[task_id].get('label', task_id)
            print(f"    - {task_label[:50]}: blocks {blocked_count} tasks")
    
    # 7. Generate Dashboard Index
    print("\n📑 Creating dashboard index...")
    dashboard_html = html_gen.generate_dashboard_index(graph_metadata)
    dashboard_path = html_gen.output_dir + "/index.html"
    
    with open(dashboard_path, 'w', encoding='utf-8') as f:
        f.write(dashboard_html)
    output_files.append(dashboard_path)
    print(f"  ✅ Saved: {dashboard_path}")
    
    print(f"\n✅ Generated {len(output_files)} composite views")
    print(f"📂 Open {dashboard_path} to see all graphs")
    
    return output_files


def run_pipeline_for_person(person_id: str, config: dict, 
                            parser: GraphDataParser,
                            builder: GraphBuilder) -> str:
    """
    Run the complete pipeline for a single person
    
    Args:
        person_id: Person's node ID
        config: Configuration dictionary
        parser: Data parser instance
        builder: Graph builder instance
        
    Returns:
        Path to generated flowchart
    """
    # Get person info
    person_info = builder.get_person_info(person_id)
    person_name = person_info.get('name', person_id)
    
    print(f"\n{'='*60}")
    print(f"Processing: {person_name} ({person_id})")
    print('='*60)
    
    # Extract person's subgraph
    print("\n🔍 Extracting subgraph...")
    subgraph = builder.extract_person_subgraph(person_id)
    
    if subgraph.number_of_nodes() == 0:
        print(f"⚠️  No data found for {person_name}")
        return None
    
    print(f"  ✅ Subgraph: {subgraph.number_of_nodes()} nodes, {subgraph.number_of_edges()} edges")
    
    # Initialize LLM client
    llm_config = config.get('llm', {})
    api_key = llm_config.get('api_key', '')
    
    if not api_key or api_key == 'YOUR_OPENAI_API_KEY_HERE':
        print("\n⚠️  WARNING: No OpenAI API key configured!")
        print("Please set your API key in config.yaml")
        print("Skipping LLM task generation...\n")
        llm_client = None
    else:
        llm_client = LLMClient(
            api_key=api_key,
            model=llm_config.get('model', 'o1-mini'),
            cache_enabled=llm_config.get('cache_enabled', True),
            cache_dir=llm_config.get('cache_dir', './cache')
        )
    
    # Generate next steps with LLM (if configured)
    if llm_client:
        task_gen = TaskGenerator(llm_client)
        
        # Generate new tasks
        new_tasks = task_gen.generate_next_steps(subgraph, person_id, person_info)
        
        if new_tasks:
            # Add tasks to graph
            subgraph = task_gen.add_tasks_to_graph(subgraph, new_tasks, person_id)
        else:
            print("  ℹ️  No new tasks generated")
    
    # Generate flowchart
    flowchart_gen = FlowchartGenerator(config)
    output_file = flowchart_gen.export(subgraph, person_id, person_name)
    
    return output_file


def main():
    """Main entry point"""
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Graph Pipeline - Task Analyzer')
    parser.add_argument('--person', type=str, help='Person ID to analyze')
    parser.add_argument('--all', action='store_true', help='Analyze all people')
    parser.add_argument('--composite', action='store_true', 
                       help='Generate composite/organizational graphs')
    parser.add_argument('--config', type=str, default='./config.yaml', 
                       help='Path to config file')
    
    args = parser.parse_args()
    
    # Print banner
    print_banner()
    
    # Load configuration
    try:
        config = load_config(args.config)
        print(f"✅ Loaded configuration from {args.config}\n")
    except Exception as e:
        print(f"❌ Failed to load config: {e}")
        sys.exit(1)
    
    # Setup logging
    logger = setup_logging(config)
    logger.info("Pipeline started")
    
    # Statistics
    stats = {}
    
    try:
        # Parse data
        data_config = config.get('data', {})
        nodes_file = data_config.get('nodes_file', './nodes.json')
        edges_file = data_config.get('edges_file', './edges.json')
        
        data_parser = GraphDataParser(nodes_file, edges_file)
        parsed_data = data_parser.parse()
        
        stats['nodes_loaded'] = len(parsed_data['nodes'])
        stats['edges_loaded'] = len(parsed_data['edges'])
        
        # Build graphs
        builder = GraphBuilder(parsed_data)
        graphs = builder.build_all()
        
        stats['graphs_built'] = len(graphs)
        
        # Initialize HTML generator
        html_gen = HTMLGenerator(config, config.get('flowchart', {}).get('output_dir', './output'))
        
        # Check if user wants composite views
        if args.composite:
            composite_files = generate_composite_views(config, builder, html_gen)
            stats['composite_graphs'] = len(composite_files)
            stats['output_files'] = composite_files
            
            # Print summary and exit
            print_summary(stats)
            logger.info("Composite graphs generated successfully")
            return
        
        # Determine which people to process
        people_to_process = []
        
        if args.all:
            # Get all people with email addresses
            all_people = data_parser.get_all_people()
            people_to_process = [
                p['id'] for p in all_people 
                if p['attributes'].get('email')
            ]
            print(f"\n📋 Processing all {len(people_to_process)} people...\n")
        
        elif args.person:
            people_to_process = [args.person]
        
        else:
            # Interactive mode - show available people
            all_people = data_parser.get_all_people()
            
            print("\n📋 Available people:")
            print("-" * 60)
            
            valid_people = [p for p in all_people if p['attributes'].get('email')]
            
            for i, person in enumerate(valid_people, 1):
                name = person['attributes'].get('name', 'Unknown')
                email = person['attributes'].get('email', '')
                print(f"{i}. {name} ({email})")
            
            print("-" * 60)
            print("\nOptions:")
            print("  - Enter a number to select a person")
            print("  - Enter 'all' to process everyone")
            print("  - Enter 'composite' to generate organizational graphs")
            print("  - Enter person ID directly")
            print("  - Press Ctrl+C to exit")
            
            try:
                choice = input("\nYour choice: ").strip()
                
                if choice.lower() == 'all':
                    people_to_process = [p['id'] for p in valid_people]
                elif choice.lower() == 'composite':
                    composite_files = generate_composite_views(config, builder, html_gen)
                    stats['composite_graphs'] = len(composite_files)
                    stats['output_files'] = composite_files
                    print_summary(stats)
                    return
                elif choice.isdigit():
                    idx = int(choice) - 1
                    if 0 <= idx < len(valid_people):
                        people_to_process = [valid_people[idx]['id']]
                    else:
                        print("❌ Invalid selection")
                        sys.exit(1)
                else:
                    people_to_process = [choice]
            
            except KeyboardInterrupt:
                print("\n\n👋 Goodbye!")
                sys.exit(0)
        
        # Process each person
        output_files = []
        tasks_generated = 0
        
        for person_id in people_to_process:
            output_file = run_pipeline_for_person(person_id, config, data_parser, builder)
            
            if output_file:
                output_files.append(output_file)
        
        # Update stats
        stats['flowcharts_created'] = len(output_files)
        stats['output_files'] = output_files
        
        # Offer to generate composite views
        if output_files:
            print("\n" + "="*60)
            print("Would you like to generate composite organizational graphs?")
            print("This shows:")
            print("  - Complete task network")
            print("  - Team collaboration patterns")
            print("  - High priority tasks")
            print("  - Upcoming deadlines")
            print("="*60)
            
            try:
                gen_composite = input("Generate composite graphs? (y/n): ").strip().lower()
                if gen_composite == 'y':
                    composite_files = generate_composite_views(config, builder, html_gen)
                    output_files.extend(composite_files)
                    stats['composite_graphs'] = len(composite_files)
                    stats['output_files'] = output_files
            except KeyboardInterrupt:
                pass
        
        # Print summary
        print_summary(stats)
        
        logger.info("Pipeline completed successfully")
    
    except KeyboardInterrupt:
        print("\n\n⚠️  Pipeline interrupted by user")
        logger.warning("Pipeline interrupted")
        sys.exit(0)
    
    except Exception as e:
        print(f"\n❌ Pipeline failed: {e}")
        logger.error(f"Pipeline failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()