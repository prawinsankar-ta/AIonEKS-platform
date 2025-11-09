"""
Database Initialization
"""
import sys
import os
from pathlib import Path
from sqlalchemy import create_engine

# Add parent directory to path to allow imports
parent_dir = str(Path(__file__).parent.parent.parent)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

# Import from platform package (need to handle the name conflict)
# We import directly from the files to avoid the platform module conflict
import importlib.util
spec = importlib.util.spec_from_file_location("config", Path(__file__).parent.parent / "config.py")
config_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(config_module)
settings = config_module.settings

spec = importlib.util.spec_from_file_location("models", Path(__file__).parent / "models.py")
models_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(models_module)
Base = models_module.Base


def init_database():
    """Initialize database and create tables"""
    engine = create_engine(settings.database_url, echo=settings.debug)
    Base.metadata.create_all(engine)
    return engine


if __name__ == "__main__":
    init_database()
    print("Database initialized successfully")

