"""Shared path constants for _dev/scripts (not used in production deploy)."""
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEV_ROOT = Path(__file__).resolve().parents[1]
