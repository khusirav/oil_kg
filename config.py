"""Shared paths and Neo4j settings (override via environment variables)."""
import os

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT_DIR, "data")

NEO4J_URL = os.environ.get("NEO4J_URL", "neo4j://127.0.0.1:7687")
NEO4J_USERNAME = os.environ.get("NEO4J_USERNAME", "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "12345678")

# Pause between LLM / export batches (rate limits, local Ollama).
LLM_BATCH_SLEEP_SEC = 15
GRAPH_EXPORT_SLEEP_SEC = 12

# plot_data.py: skip leading points when CSV rows are a single comma-separated line.
PLOT_DATA_SKIP_PREFIX = 300
PLOT_ROLLING_WINDOW = 100