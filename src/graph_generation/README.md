# 📊 Graph Pipeline - AI-Powered Task Analyzer

Transform your email and task data into actionable flowcharts with AI-generated next steps.

## 🚀 Quick Start

### 1. Setup Files

Place these files in `src/graph_generation/`:

```
src/graph_generation/
├── config.yaml              ← Add your OpenAI API key here
├── parser.py
├── graph_builder.py
├── llm.py
├── flowchart.py
├── utils.py
├── main.py
├── check_setup.py
├── setup.sh                 ← Linux/Mac setup script
├── setup.bat                ← Windows setup script
├── requirements.txt
└── README.md
```

### 2. Run Setup Script

**Linux/Mac:**
```bash
cd src/graph_generation
chmod +x setup.sh
./setup.sh
```

**Windows:**
```bash
cd src\graph_generation
setup.bat
```

**Or manual setup:**
```bash
cd src/graph_generation
pip install -r requirements.txt
```

### 3. Configure OpenAI API Key

**Edit `config.yaml` and add your API key:**

```yaml
llm:
  api_key: "sk-your-actual-api-key-here"  # ← REPLACE THIS
```

### 4. Verify Setup

```bash
python check_setup.py
```

This will verify:
- ✅ Python version (3.8+)
- ✅ All dependencies installed
- ✅ Config file valid
- ✅ Data files accessible
- ✅ Output directories created

### 5. Run the Pipeline

```bash
# Interactive mode (choose a person or composite graphs)
python main.py

# Analyze a specific person
python main.py --person "person_sarah.chen_at_sweethavenbakery.com"

# Analyze everyone
python main.py --all

# Generate composite organizational graphs
python main.py --composite
```

**NEW: Composite Graphs** 🌐

Generate comprehensive organizational views:
- **Complete Task Network**: All people, tasks, and relationships
- **Team Collaboration**: How team members work together  
- **High Priority Tasks**: Critical items needing attention
- **Upcoming Deadlines**: Tasks due within 7 days
- **Dashboard Index**: Beautiful landing page with all graphs

## 📁 Project Structure

Your MAILPAL structure with graph_generation:

```
MAILPAL/
├── data/
│   ├── processed/
│   │   ├── nodes.json       ← Your data (auto-detected)
│   │   └── edges.json       ← Your data (auto-detected)
│   └── raw/
├── src/
│   ├── extractors/
│   ├── graph_generation/    ← NEW: All pipeline files go here
│   │   ├── config.yaml      ← Configure here
│   │   ├── main.py          ← Run this
│   │   ├── check_setup.py   ← Pre-flight checks
│   │   ├── output/          ← Generated flowcharts
│   │   └── cache/           ← LLM response cache
│   ├── nlp/
│   ├── pipeline/
│   └── ...
```

## 🎯 What It Does

1. **Parses** your graph data from `data/processed/`
2. **Builds** communication, task, and workflow graphs
3. **Extracts** person-specific subgraphs
4. **Analyzes** with AI (o1-mini by default) to generate next steps
5. **Creates** beautiful interactive flowcharts with priorities

## 🎨 Output

The pipeline generates for each person:

- `output/person_name_flowchart.html` - Interactive visualization
- `output/person_name_flowchart.mmd` - Raw Mermaid code

Open the HTML file in your browser to see:
- 🤖 **Purple boxes**: AI-suggested tasks
- 🔴 **Red boxes**: High priority tasks
- 🟡 **Yellow boxes**: Medium priority tasks
- 🟢 **Green boxes**: Low priority tasks

## ⚙️ Configuration Options

Edit `config.yaml` to customize:

### Data Paths (Pre-configured for MAILPAL)
```yaml
data:
  nodes_file: "../../data/processed/nodes.json"
  edges_file: "../../data/processed/edges.json"
```

### LLM Settings
```yaml
llm:
  api_key: "YOUR_KEY_HERE"
  model: "o1-mini"          # or "o1-preview", "gpt-4o"
  cache_enabled: true       # Save money by caching responses
```

### Flowchart Settings
```yaml
flowchart:
  max_tasks: 25             # Maximum tasks to show
  show_completed: false     # Include completed tasks
  colors:
    high_priority: "#ff6b6b"
    medium_priority: "#ffd93d"
    low_priority: "#51cf66"
```

## 💡 Model Selection Guide

| Model | Use Case | Cost | Speed |
|-------|----------|------|-------|
| `o1-mini` | ✅ Recommended - Good reasoning, affordable | $ | Fast |
| `o1-preview` | Complex multi-step reasoning | $$ | Slow |
| `gpt-4o` | Simple task generation | $ | Very Fast |

## 🔍 Example Usage

```bash
# From src/graph_generation directory
python main.py --person "person_sarah.chen_at_sweethavenbakery.com"

# Output:
# 📂 Loading graph data...
# ✅ Loaded 92 nodes
# ✅ Loaded 141 edges
# 🔨 Building graphs...
#   ✅ Communication: 25 nodes, 48 edges
#   ✅ Task: 45 nodes, 67 edges
#   ✅ Workflow: 58 nodes, 89 edges
# 
# ============================================================
# Processing: Sarah Chen (person_sarah.chen_at_sweethavenbakery.com)
# ============================================================
# 
# 🔍 Extracting subgraph...
#   ✅ Subgraph: 18 nodes, 23 edges
# 
# 🧠 Generating next steps for Sarah Chen...
#   🤖 Calling o1-mini...
#   ✅ Generated 4 new tasks
#   ✅ Added 4 tasks to graph
# 
# 📊 Generating flowchart for Sarah Chen...
#   ✅ Saved to: output/person_sarah_chen_at_sweethavenbakery_com_flowchart.html
```

## 🐛 Troubleshooting

### Setup Issues

**Run the check script:**
```bash
python check_setup.py
```

This will diagnose common problems.

### "No OpenAI API key configured"
- Edit `config.yaml` and replace `YOUR_OPENAI_API_KEY_HERE` with your actual key
- Make sure it starts with `sk-`

### "Could not find file: nodes.json"
- Verify files exist at: `../../data/processed/nodes.json` and `edges.json`
- Or update the paths in `config.yaml`

### "No data found for person"
- The person might not have any tasks assigned
- Check that the person ID is correct
- Try `python main.py` (interactive mode) to see all available people

### Module not found errors
```bash
pip install -r requirements.txt
```

### Permission errors (Linux/Mac)
```bash
chmod +x setup.sh
chmod +x main.py
```

## 💰 Cost Estimation

With caching enabled:

- **o1-mini**: ~$0.03-0.15 per person analyzed
- **o1-preview**: ~$0.30-1.50 per person analyzed
- **gpt-4o**: ~$0.01-0.05 per person analyzed

First run costs more, subsequent runs use cache (free).

## 📊 Advanced Usage

### Running from Different Directory

If you need to run from a different location, adjust paths in config.yaml:

```yaml
data:
  nodes_file: "/absolute/path/to/MAILPAL/data/processed/nodes.json"
  edges_file: "/absolute/path/to/MAILPAL/data/processed/edges.json"
```

### Custom Prompts

Edit `llm.py` → `TaskGenerator.generate_next_steps()` to customize the AI prompt.

### Batch Processing

```bash
# Process all people and save results
python main.py --all > results.log 2>&1
```

### Integration with Other Scripts

```python
from parser import GraphDataParser
from graph_builder import GraphBuilder
from llm import LLMClient, TaskGenerator

# Your integration code here
```

## 🤝 Integration with MAILPAL Pipeline

This graph_generation module is designed to work with your existing MAILPAL pipeline:

1. Your extractors generate emails → `data/raw/`
2. Your pipeline processes → `data/processed/nodes.json` & `edges.json`
3. This module reads processed data and generates flowcharts
4. Output goes to `src/graph_generation/output/`

## 📝 Files Explanation

| File | Purpose |
|------|---------|
| `config.yaml` | Configuration (API key, paths, settings) |
| `parser.py` | Load and validate JSON data |
| `graph_builder.py` | Build NetworkX graphs |
| `llm.py` | OpenAI API client & task generation |
| `flowchart.py` | Generate Mermaid flowcharts |
| `utils.py` | Logging, config loading, helpers |
| `main.py` | Main orchestration script |
| `check_setup.py` | Pre-flight verification |
| `requirements.txt` | Python dependencies |

## 🚦 Workflow

```
1. check_setup.py     → Verify everything is ready
2. main.py            → Run the pipeline
3. output/*.html      → View results in browser
```

## 📝 License

MIT License - feel free to use and modify!

---

**Need help?** 
- Check `pipeline.log` for detailed execution information
- Run `python check_setup.py` to diagnose issues
- Ensure your OpenAI API key is valid and has credits

---

## 📋 Complete Setup Checklist

- [ ] Copy all files to `src/graph_generation/`
- [ ] Run setup script (`setup.sh` or `setup.bat`)
- [ ] Add OpenAI API key to `config.yaml`
- [ ] Run `python check_setup.py` to verify
- [ ] Confirm data files exist at `../../data/processed/`
- [ ] Run `python main.py` to test
- [ ] Open generated HTML in browser

## 🎓 Understanding the Output

### Flowchart Elements

**Nodes:**
- **Circle** = Start point (person's name)
- **Rectangle** = Regular task
- **Rounded rectangle** = Completed task

**Colors:**
- **Purple (thick border)** = AI-generated suggestions
- **Red** = High priority
- **Yellow** = Medium priority  
- **Green** = Low priority
- **Gray** = Completed

**Edges:**
- **Solid line** = Direct relationship
- **Dotted line** = AI-suggested connection

### Reading the Flowchart

1. Start at the top (person's name)
2. Purple boxes show AI recommendations (do these first!)
3. Red boxes are urgent existing tasks
4. Follow arrows to see dependencies
5. Gray boxes show completed work (context)

## 🔄 Typical Workflow

### Daily Use:
```bash
# Morning: Check your tasks
python main.py --person "your_person_id"

# Review the generated flowchart
# Focus on purple (AI-suggested) and red (high-priority) tasks
```

### Weekly Use:
```bash
# Review entire team
python main.py --all

# Check output/ folder for everyone's flowcharts
```

## 🛠️ Customization Tips

### Adjust AI Behavior

In `llm.py`, modify the prompt in `TaskGenerator.generate_next_steps()`:

```python
prompt = f"""{graph_text}

## Your Task
You are a [customize role here]. Based on the analysis:

1. [customize instructions]
2. [customize instructions]
3. [customize instructions]

[customize output format]
"""
```

### Change Visual Style

In `config.yaml`, customize colors:

```yaml
flowchart:
  colors:
    high_priority: "#your_color"
    medium_priority: "#your_color"
    low_priority: "#your_color"
    completed: "#your_color"
```

### Filter Task Types

In `graph_builder.py`, modify `extract_person_subgraph()` to include/exclude specific node types.

## 📈 Performance Tips

### Speed Up Processing

1. **Use caching** (enabled by default)
2. **Use faster model**: Change to `gpt-4o` in config
3. **Reduce max_tasks**: Lower `max_tasks` in config
4. **Batch processing**: Use `--all` for multiple people at once

### Reduce Costs

1. **Keep cache enabled** (saves ~80% on repeat runs)
2. **Use o1-mini** instead of o1-preview
3. **Limit task count** with `max_tasks`
4. **Run less frequently** for stable workflows

## 🔐 Security Notes

- **Never commit** `config.yaml` with your API key
- Add to `.gitignore`:
  ```
  src/graph_generation/config.yaml
  src/graph_generation/cache/
  src/graph_generation/output/
  src/graph_generation/pipeline.log
  ```
- Use environment variables in production:
  ```bash
  export OPENAI_API_KEY="sk-..."
  python main.py
  ```

## 🤖 How the AI Works

### What the AI Sees:

1. **Person's name and role**
2. **All current tasks** with status, priority, due dates
3. **Collaborators** they work with
4. **Task descriptions** and context

### What the AI Generates:

1. **Analysis** of current workload
2. **3-5 actionable next steps**
3. **Priority recommendations**
4. **Reasoning** for each suggestion

### AI Model Choice:

- **o1-mini**: Best balance of cost/quality
  - Multi-hop reasoning
  - Considers dependencies
  - Understands context
  - ~$0.05 per person

- **gpt-4o**: Faster but simpler
  - Basic task generation
  - Less contextual awareness
  - ~$0.01 per person

## 📞 Support & Troubleshooting

### Common Issues:

**Issue**: `ModuleNotFoundError: No module named 'networkx'`
**Solution**: `pip install -r requirements.txt`

**Issue**: `FileNotFoundError: nodes.json`
**Solution**: Check paths in config.yaml match your data location

**Issue**: `API key invalid`
**Solution**: Verify your OpenAI API key starts with `sk-` and has credits

**Issue**: `No tasks generated`
**Solution**: Check person has tasks in the data, try different model

**Issue**: Flowchart too crowded
**Solution**: Reduce `max_tasks` in config.yaml

### Debug Mode:

Enable detailed logging:
```yaml
logging:
  level: "DEBUG"  # Change from INFO to DEBUG
```

Then check `pipeline.log` for detailed execution trace.

## 🔮 Future Enhancements

Potential additions you can make:

- [ ] Thread/project-based subgraphs
- [ ] Organization-wide views
- [ ] Time-window filtering
- [ ] Email content analysis
- [ ] Slack/Teams integration
- [ ] Calendar integration
- [ ] Priority prediction ML model
- [ ] Automated daily summaries
- [ ] Mobile-friendly output
- [ ] Real-time updates

## 📚 Additional Resources

- [NetworkX Documentation](https://networkx.org/)
- [OpenAI API Docs](https://platform.openai.com/docs)
- [Mermaid Syntax](https://mermaid.js.org/)
- [YAML Configuration](https://yaml.org/)

---

Made with ❤️ for the MAILPAL project_sweethavenbakery_com_flowchart.html
```

## 🐛 Troubleshooting

### "No OpenAI API key configured"
- Edit `config.yaml` and replace `YOUR_OPENAI_API_KEY_HERE` with your actual key

### "Could not find file: nodes.json"
- Make sure `nodes.json` and `edges.json` are in the same directory as `main.py`
- Or update the paths in `config.yaml`:
  ```yaml
  data:
    nodes_file: "./path/to/nodes.json"
    edges_file: "./path/to/edges.json"
  ```

### "No data found for person"
- The person might not have any tasks assigned
- Check that the person ID is correct
- Try `python main.py` (interactive mode) to see all available people

### LLM responses are cached
- Delete the `./cache` directory to force fresh API calls
- Or set `cache_enabled: false` in `config.yaml`

## 💰 Cost Estimation

With caching enabled:

- **o1-mini**: ~$0.03-0.15 per person analyzed
- **o1-preview**: ~$0.30-1.50 per person analyzed
- **gpt-4o**: ~$0.01-0.05 per person analyzed

First run costs more, subsequent runs use cache (free).

## 📊 Advanced Usage

### Custom Prompts

Edit `llm.py` → `TaskGenerator.generate_next_steps()` to customize the AI prompt.

### Multiple Providers

The code is structured to easily add Anthropic Claude or local models:
- Modify `LLMClient` in `llm.py`
- Add provider-specific logic

### Export Formats

Currently exports:
- HTML (interactive)
- Mermaid (.mmd)

To add more formats, extend `FlowchartGenerator` in `flowchart.py`.

## 🤝 Contributing

Feel free to extend this pipeline:
- Add more graph types (procurement, timeline)
- Implement additional extractors (thread, organization, time-window)
- Create custom visualizations
- Add validation agents

## 📝 License

MIT License - feel free to use and modify!

---

**Need help?** Check the logs in `pipeline.log` for detailed execution information.