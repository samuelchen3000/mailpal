"""
Run Entity Extraction Pipeline
Script to execute extraction on toy bakery data
"""

import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.pipeline.extraction_pipeline import ExtractionPipeline


def load_email_data(filepath: str = "data/raw/bakery_emails_toy_data.json") -> list:
    """Load email data from JSON file"""
    with open(filepath, "r") as f:
        data = json.load(f)
    return data.get("emails", [])


def main():
    """Main execution function"""
    
    print("=" * 60)
    print("EMAIL CHAIN ENTITY EXTRACTION PIPELINE")
    print("=" * 60)
    print()
    
    # Load email data
    print("Loading email data...")
    try:
        emails = load_email_data()
        print(f"✓ Loaded {len(emails)} emails\n")
    except FileNotFoundError:
        print("✗ Error: bakery_emails_toy_data.json not found")
        print("  Please ensure the toy data file exists in data/raw/")
        return
    
    # Initialize pipeline
    print("Initializing extraction pipeline...")
    pipeline = ExtractionPipeline(config={
        "spacy_model": "en_core_web_sm"
    })
    print("✓ Pipeline initialized\n")
    
    # Run extraction
    print("-" * 60)
    nodes, edges = pipeline.process_emails(emails)
    print("-" * 60)
    print()
    
    # Print summary
    summary = pipeline.get_extraction_summary()
    print("\n📊 EXTRACTION SUMMARY")
    print("=" * 60)
    print(f"Total Nodes: {summary['total_nodes']}")
    print(f"Total Edges: {summary['total_edges']}")
    print()
    
    print("Nodes by Type:")
    for node_type, count in summary['nodes_by_type'].items():
        print(f"  • {node_type}: {count}")
    print()
    
    print("Edges by Type:")
    for edge_type, count in summary['edges_by_type'].items():
        print(f"  • {edge_type}: {count}")
    print()
    
    # Export results
    print("-" * 60)
    pipeline.export_to_json(output_dir="data/processed")
    print("-" * 60)
    print()
    
    # Display sample entities
    print("\n🔍 SAMPLE EXTRACTED ENTITIES")
    print("=" * 60)
    
    # Sample persons
    persons = [n for n in nodes if n.node_type == "person"][:5]
    if persons:
        print("\nSample People:")
        for person in persons:
            print(f"  • {person.label} ({person.email_address})")
            if person.role:
                print(f"    Role: {person.role}")
    
    # Sample tasks
    tasks = [n for n in nodes if n.node_type == "task"][:5]
    if tasks:
        print("\nSample Tasks:")
        for task in tasks:
            print(f"  • {task.label}")
            print(f"    Priority: {task.priority} | Status: {task.status}")
            if task.assignee:
                print(f"    Assigned to: {task.assignee}")
    
    # Sample edges
    print("\nSample Communication Edges:")
    comm_edges = [e for e in edges if "EMAIL" in e.edge_type][:5]
    for edge in comm_edges:
        print(f"  • {edge.source} --[{edge.edge_type}]--> {edge.target}")
    
    print("\n" + "=" * 60)
    print("✓ Extraction complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()