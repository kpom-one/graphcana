#!/usr/bin/env python3
"""
Simple development server for interactive game state viewing.

Usage: python server.py
Then open http://localhost:5000
"""

from flask import Flask, jsonify, send_from_directory, request, redirect
from pathlib import Path
from io import StringIO
import sys

# Import rules engine
from server import app

if __name__ == "__main__":
    print("Starting development server...")
    print("Open http://localhost:8008 in your browser")
    with app.app_context():
        print("Registered routes:")
        for rule in app.url_map.iter_rules():
            print(f"{rule.endpoint:25s} -> {rule.methods} {rule}")
    app.run(debug=True, port=8008)
