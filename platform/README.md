# AIonEKS Configuration Platform

A web-based platform for configuring and deploying AI/ML workloads on Amazon EKS using AIonEKS blueprints.

## Features

- **Dual-Mode Interface**: Beginner mode with one-click templates and expert mode with full control
- **Blueprint Management**: Discover and configure AIonEKS blueprints
- **Configuration Builder**: Generate Terraform configurations with validation
- **Deployment Orchestration**: Deploy and manage EKS clusters
- **AWS Integration**: AWS SSO authentication and service discovery
- **CLI Tool**: Expert-focused command-line interface

## Quick Start

### Prerequisites

- Python 3.11+
- AWS CLI configured
- Access to AIonEKS repository (cloned in parent directory)

### Installation

```bash
cd platform
pip install -r requirements.txt
```

### Configuration

Copy `.env.example` to `.env` and update:

```bash
cp .env.example .env
# Edit .env with your settings
```

### Run the Application

```bash
python -m platform.main
```

Or using uvicorn:

```bash
uvicorn platform.main:app --reload
```

The API will be available at `http://localhost:8000`

### API Documentation

Once running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Project Structure

```
platform/
├── api/              # FastAPI route handlers
├── auth/             # Authentication modules
├── blueprints/       # Blueprint definitions and templates
├── cli/              # CLI tool
├── database/         # Database models and migrations
├── models/           # Pydantic data models
├── services/         # Business logic services
└── main.py          # Application entry point
```

## Usage

### Beginner Mode

1. Login with AWS credentials
2. Select a one-click template (e.g., "Deploy Hugging Face Model")
3. Fill minimal required fields
4. Deploy

### Expert Mode

1. Login with AWS credentials
2. Select blueprint or create custom configuration
3. Configure all parameters
4. Review Terraform preview
5. Deploy

### CLI Usage

```bash
# Export configuration
python -m platform.cli.main export-config <blueprint_id> -o config.json

# Check cluster status
python -m platform.cli.main status <cluster_name>

# Direct Terraform access
python -m platform.cli.main terraform <workspace_path> <terraform-command>
```

## Development

### Running Tests

```bash
pytest
```

### Database Setup

```bash
python -m platform.database.init_db
```

## License

Apache 2.0

