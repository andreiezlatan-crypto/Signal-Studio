"""Shared project resources, independent of the working directory."""
from pathlib import Path

PROJECT_ROOT=Path(__file__).resolve().parent.parent
DOCS_DIR=PROJECT_ROOT/"docs"
ASSETS_DIR=PROJECT_ROOT/"assets"
EXAMPLES_DIR=PROJECT_ROOT/"examples"
