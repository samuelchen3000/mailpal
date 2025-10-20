# Email Chain to Knowledge Graph Pipeline

A modular NLP pipeline that extracts entities and relationships from email chains and prepares them for NetworkX directed graph visualization.

## 🎯 Overview

This pipeline processes email chains to extract:
- **Entities**: People, Organizations, Tasks, Events
- **Relationships**: Communication patterns, Task assignments, Dependencies
- **Output**: JSON formatted for NetworkX DAG construction

## 📁 Project Structure

```
email-chain-graph/
├── data/
│   ├── raw/                    # Input email data
│   └── processed/              # Extracted entities & relationships
├── src/
│   ├── schemas/                # Node and edge definitions
│   ├── extractors/             # Entity extraction modules
│   ├── relationships/          # Relationship builders
│   ├── nlp/                    # NLP processors
│   └── pipeline/               # Main orchestration
├── scripts/                    # Utility scripts
└── requirements.txt
```

## 🚀 Quick Start

### 1. Create Project Directory

```bash
# Create the main project directory
mkdir email-chain-graph
cd email-chain-graph

# Create subdirectories
mkdir -p data/raw data/processed src/schemas src/extractors src/relationships src/nlp src/pipeline src/utils scripts tests
```

### 2. Set Up Python Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
# Install required packages
pip install spacy pandas pydantic PyYAML python-dateutil dateparser loguru

# Download spaCy model
python -m spacy download en_core_web_sm
```

### 4. Copy Source Files

Copy all the Python files from the artifacts into their respective directories:

**Schemas** (`src/schemas/`):
- `node_schema.py`
- `edge_schema.py`

**NLP** (`src/nlp/`):
- `spacy_processor.py`
- `pattern_matcher.py`

**Extractors** (`src/extractors/`):
- `base_extractor.py`
- `person_extractor.py`
- `task_extractor.py`

**Relationships** (`src/relationships/`):
- `communication_edges.py`
- `assignment_edges.py`

**Pipeline** (`src/pipeline/`):
- `extraction_pipeline.py`

**Scripts** (`scripts/`):
- `run_extraction.py`

**Data** (`data/raw/`):
- Create and save the toy data as `bakery_emails_toy_data.json`

### 5. Add `__init__.py` Files

```bash
# Create empty __init__.py files for Python packages
touch src/__init__.py
touch src/schemas/__init__.py
touch src/extractors/__init__.py
touch src/relationships/__init__.py
touch src/nlp/__init__.py
touch src/pipeline/__init__.py
touch src/utils/__init__.py
```

### 6. Run the Pipeline

```bash
# Run extraction on toy bakery data
python scripts/run_extraction.py
```

## 📊 Expected Output

After running, you should see:

```
==============================================================
EMAIL CHAIN ENTITY EXTRACTION PIPELINE
==============================================================

Loading email data...
✓ Loaded 13 emails

Initializing extraction pipeline...
✓ Pipeline initialized

------------------------------------------------------------
Processing 13 emails...
Extracting entities...
  - Extracted 6 unique persons
  - Extracted 7 tasks
Building relationships...
  - Built 39 communication edges
  - Built 14 assignment edges
Extraction complete: 13 nodes, 53 edges
------------------------------------------------------------

📊 EXTRACTION SUMMARY
==============================================================
Total Nodes: 13
Total Edges: 53

Nodes by Type:
  • person: 6
  • task: 7

Edges by Type:
  • sends_email: 13
  • receives_email: 13
  • cc_on_email: 13
  • assigns_task: 7
  • assigned_to: 7

------------------------------------------------------------
Exported to data/processed/
  - nodes.json (13 nodes)
  - edges.json (53 edges)
------------------------------------------------------------

✓ Extraction complete!
```

## 📄 Output Files

### `data/processed/nodes.json`
```json
{
  "nodes": [
    {
      "id": "person_sarah_chen_at_sweethavenbakery_com",
      "type": "person",
      "attributes": {
        "type": "person",
        "label": "Sarah Chen",
        "email": "sarah.chen@sweethavenbakery.com",
        "name": "Sarah Chen",
        "role": "sender"
      }
    }
  ],
  "count": 13
}
```

### `data/processed/edges.json`
```json
{
  "edges": [
    {
      "source": "person_sarah_chen_at_sweethavenbakery_com",
      "target": "person_mark_johnson_at_flourmill_com",
      "type": "sends_email",
      "attributes": {
        "type": "sends_email",
        "weight": 2.0,
        "email_id": "001",
        "subject": "Urgent: Flour Order for Holiday Rush"
      }
    }
  ],
  "count": 53
}
```

## 🔧 CLI Commands

### Basic Usage

```bash
# Run full extraction pipeline
python scripts/run_extraction.py

# With Python path (if imports fail)
PYTHONPATH=. python scripts/run_extraction.py
```

### Advanced Usage

```python
# In Python script or notebook
from src.pipeline.extraction_pipeline import ExtractionPipeline
import json

# Load your email data
with open("data/raw/your_emails.json") as f:
    emails = json.load(f)["emails"]

# Run pipeline
pipeline = ExtractionPipeline()
nodes, edges = pipeline.process_emails(emails)

# Get summary
summary = pipeline.get_extraction_summary()
print(summary)

# Export results
pipeline.export_to_json("data/processed")
```

## 🧪 Testing Your Setup

Create a test script (`test_setup.py`):

```python
import sys
print("Python path:")
for p in sys.path:
    print(f"  {p}")

try:
    import spacy
    print("\n✓ spacy installed")
    nlp = spacy.load("en_core_web_sm")
    print("✓ en_core_web_sm model loaded")
except Exception as e:
    print(f"\n✗ Error: {e}")

try:
    from src.pipeline.extraction_pipeline import ExtractionPipeline
    print("✓ Pipeline imports successful")
except Exception as e:
    print(f"✗ Import error: {e}")
```

Run: `python test_setup.py`

## 🐛 Troubleshooting

### Import Errors

If you get `ModuleNotFoundError`:

```bash
# Add project root to Python path
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Or run with PYTHONPATH prefix
PYTHONPATH=. python scripts/run_extraction.py
```

### spaCy Model Not Found

```bash
# Re-download the model
python -m spacy download en_core_web_sm

# Verify installation
python -c "import spacy; spacy.load('en_core_web_sm')"
```

### File Not Found Errors

Ensure your directory structure matches exactly:
```bash
# Check structure
tree -L 3 email-chain-graph/

# Verify toy data exists
ls -la data/raw/bakery_emails_toy_data.json
```

## 📚 Next Steps

1. **Build NetworkX Graph**: Use the exported JSON to create your DAG
2. **Add Visualization**: Integrate Plotly/Dash for interactive display
3. **Extend Extractors**: Add Organization and Event extractors
4. **Custom Email Data**: Replace toy data with your own emails

## 🔗 Integration with NetworkX

```python
import networkx as nx
import json

# Load extracted data
with open("data/processed/nodes.json") as f:
    nodes_data = json.load(f)

with open("data/processed/edges.json") as f:
    edges_data = json.load(f)

# Create directed graph
G = nx.DiGraph()

# Add nodes
for node in nodes_data["nodes"]:
    G.add_node(node["id"], **node["attributes"])

# Add edges
for edge in edges_data["edges"]:
    G.add_edge(
        edge["source"], 
        edge["target"], 
        **edge["attributes"]
    )

print(f"Graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")

# Analyze graph
print(f"Is DAG: {nx.is_directed_acyclic_graph(G)}")
```

## 📝 License

MIT License - Feel free to use and modify for your projects.

## 🤝 Contributing

This is a modular pipeline designed for extension. Add new extractors by:
1. Inheriting from `BaseExtractor`
2. Implementing `extract()` and `get_node_type()` methods
3. Registering in `ExtractionPipeline`

---

**Built with**: spaCy, NetworkX, Pydantic, Python 3.8+