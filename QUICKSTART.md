# AIonEKS Platform - Quick Start Guide

## Installation Complete! ✅

All dependencies have been installed successfully.

## Running the Platform

### Option 1: Using the helper script (Recommended)
```bash
cd /Users/prawinsankar/Downloads/Projects/kubogent
./run_platform.sh
```

### Option 2: Manual run
```bash
cd /Users/prawinsankar/Downloads/Projects/kubogent
source venv/bin/activate
cd platform
PYTHONPATH=.. python main.py
```

### Option 3: Using uvicorn directly
```bash
cd /Users/prawinsankar/Downloads/Projects/kubogent
source venv/bin/activate
cd platform
PYTHONPATH=.. uvicorn main:app --reload
```

## Initialize Database

```bash
cd /Users/prawinsankar/Downloads/Projects/kubogent
source venv/bin/activate
cd platform
PYTHONPATH=.. python database/init_db.py
```

## Access the API

Once running, the API will be available at:
- **API**: http://localhost:8000
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Note on Package Name

The `platform` directory name conflicts with Python's built-in `platform` module. To avoid issues:
- Always run from the `platform/` directory with `PYTHONPATH=..`
- Or use the helper script `run_platform.sh`
- Future versions may rename the package to avoid this conflict

## Next Steps

1. Initialize the database: `PYTHONPATH=.. python database/init_db.py`
2. Start the server: `PYTHONPATH=.. python main.py`
3. Access the API documentation at http://localhost:8000/docs
4. Test authentication: `POST /api/auth/login` with AWS credentials

