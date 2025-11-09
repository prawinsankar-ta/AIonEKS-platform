#!/bin/bash
# Start script for AIonEKS Platform

cd "$(dirname "$0")"
source ../venv/bin/activate

# Kill any process on port 8000
lsof -ti:8000 | xargs kill -9 2>/dev/null

# Start the server
echo "Starting AIonEKS Platform..."
echo "API will be available at: http://localhost:8000"
echo "Swagger UI: http://localhost:8000/docs"
echo ""
python main.py

