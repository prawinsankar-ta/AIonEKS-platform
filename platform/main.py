"""
AIonEKS Configuration Platform - Main Application Entry Point
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

app = FastAPI(
    title="AIonEKS Configuration Platform",
    description="Platform for configuring and deploying AI/ML workloads on EKS",
    version="1.0.0"
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    """Initialize database and cleanup expired sessions on startup"""
    import sys
    from pathlib import Path
    
    # Add current directory to path
    current_dir = Path(__file__).parent
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))
    
    try:
        # Initialize database tables
        from database.init_db import init_database
        init_database()
        print("✓ Database initialized successfully")
        
        # Cleanup expired sessions on startup
        from auth.session_manager import get_session_manager
        session_manager = get_session_manager()
        session_manager.cleanup_expired_sessions()
        print("✓ Expired sessions cleaned up")
    except Exception as e:
        print(f"Warning: Database initialization error: {e}")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
async def root():
    """Serve the main UI"""
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "AIonEKS Configuration Platform API", "version": "1.0.0"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

# Include routers
import sys
import os
from pathlib import Path

# Add current directory to path to allow relative imports
current_dir = Path(__file__).parent
if str(current_dir) not in sys.path:
    sys.path.insert(0, str(current_dir))

# Import routers using relative imports from current directory
try:
    from api import blueprints, config, auth, aws, deployments, clusters, training, inference
    app.include_router(blueprints.router)
    app.include_router(config.router)
    app.include_router(auth.router)
    app.include_router(aws.router)
    app.include_router(deployments.router)
    app.include_router(clusters.router)
    app.include_router(training.router)
    app.include_router(inference.router)
except ImportError as e:
    print(f"Warning: Could not import routers: {e}")
    print(f"Current directory: {os.getcwd()}")
    print(f"Python path: {sys.path[:3]}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
