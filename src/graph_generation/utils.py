"""
utils.py - Helper functions and utilities
"""
import logging
import sys
from typing import Dict
import yaml


def setup_logging(config: Dict):
    """Configure logging based on config"""
    log_config = config.get('logging', {})
    level = log_config.get('level', 'INFO')
    log_file = log_config.get('file', './pipeline.log')
    console = log_config.get('console', True)
    
    # Create logger
    logger = logging.getLogger('graph_pipeline')
    logger.setLevel(getattr(logging, level))
    
    # Format
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # File handler
    file_handler = logging.FileHandler(log_file)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # Console handler
    if console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    return logger


def load_config(config_path: str = './config.yaml') -> Dict:
    """Load configuration from YAML file"""
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        print(f"❌ Config file not found: {config_path}")
        print("Creating default config...")
        create_default_config(config_path)
        raise
    except Exception as e:
        print(f"❌ Error loading config: {e}")
        raise


def create_default_config(path: str = './config.yaml'):
    """Create a default configuration file"""
    default_config = {
        'llm': {
            'api_key': 'YOUR_OPENAI_API_KEY_HERE',
            'model': 'o1-mini',
            'temperature': 0.3,
            'max_tokens': 4000,
            'cache_enabled': True,
            'cache_dir': './cache'
        },
        'graphs': {
            'enabled_types': ['communication', 'task', 'workflow'],
            'min_edge_weight': 0.5,
            'include_completed_tasks': False
        },
        'flowchart': {
            'format': 'html',
            'max_tasks': 25,
            'show_completed': False,
            'colors': {
                'high_priority': '#ff6b6b',
                'medium_priority': '#ffd93d',
                'low_priority': '#51cf66',
                'completed': '#a0a0a0'
            },
            'output_dir': './output'
        },
        'data': {
            'nodes_file': './nodes.json',
            'edges_file': './edges.json'
        },
        'logging': {
            'level': 'INFO',
            'file': './pipeline.log',
            'console': True
        }
    }
    
    with open(path, 'w') as f:
        yaml.dump(default_config, f, default_flow_style=False)
    
    print(f"✅ Created default config at {path}")


def print_banner():
    """Print welcome banner"""
    banner = """
╔══════════════════════════════════════════════════════╗
║                                                      ║
║        📊 GRAPH PIPELINE - TASK ANALYZER            ║
║        Powered by NetworkX & OpenAI                 ║
║                                                      ║
╚══════════════════════════════════════════════════════╝
"""
    print(banner)


def print_summary(stats: Dict):
    """Print execution summary"""
    print("\n" + "="*60)
    print("EXECUTION SUMMARY")
    print("="*60)
    
    if 'nodes_loaded' in stats:
        print(f"📦 Nodes loaded: {stats['nodes_loaded']}")
    if 'edges_loaded' in stats:
        print(f"🔗 Edges loaded: {stats['edges_loaded']}")
    if 'graphs_built' in stats:
        print(f"🔨 Graphs built: {stats['graphs_built']}")
    if 'tasks_generated' in stats:
        print(f"🤖 AI tasks generated: {stats['tasks_generated']}")
    if 'flowcharts_created' in stats:
        print(f"📊 Flowcharts created: {stats['flowcharts_created']}")
    if 'output_files' in stats:
        print(f"\n📁 Output files:")
        for file in stats['output_files']:
            print(f"   - {file}")
    
    print("="*60)
    print("✅ Pipeline completed successfully!")
    print("="*60 + "\n")