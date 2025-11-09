"""
Application Configuration
"""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    app_name: str = "AIonEKS Configuration Platform"
    debug: bool = os.getenv("DEBUG", "False").lower() == "true"
    secret_key: str = os.getenv("SECRET_KEY", "change-me-in-production")
    
    # Database
    database_url: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///./aioneks_platform.db"
    )
    
    # AWS Configuration
    aws_region: str = os.getenv("AWS_REGION", "us-west-2")
    aws_profile: Optional[str] = os.getenv("AWS_PROFILE", None)
    
    # AIonEKS Repository Path
    aioneks_repo_path: str = os.getenv(
        "AIONEKS_REPO_PATH",
        os.path.join(os.path.dirname(os.path.dirname(__file__)), "ai-on-eks")
    )
    
    # Terraform
    terraform_workspace_dir: str = os.getenv(
        "TERRAFORM_WORKSPACE_DIR",
        os.path.join(os.path.dirname(os.path.dirname(__file__)), "terraform_workspaces")
    )
    
    # Session
    session_timeout_minutes: int = int(os.getenv("SESSION_TIMEOUT_MINUTES", "60"))
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

