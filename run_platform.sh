#!/bin/bash
# Helper script to run the AIonEKS Platform

cd "$(dirname "$0")"
source venv/bin/activate

# Set PYTHONPATH to include current directory
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Run the platform
cd platform
python main.py

