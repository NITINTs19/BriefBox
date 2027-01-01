"""Vercel starts here. The API itself is in backend_rakesh/app.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend_rakesh.app import app  # noqa: E402,F401
