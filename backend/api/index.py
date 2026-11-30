"""Vercel entry point for the zero-cost edge API."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loopsend.edge import create_edge_app

app = create_edge_app()
