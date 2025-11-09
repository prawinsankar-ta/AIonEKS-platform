"""
Cluster Configuration Models
"""
from pydantic import BaseModel, Field, field_validator
from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum


class DeploymentStatus(str, Enum):
    """Deployment status enumeration"""
    PENDING = "pending"
    DEPLOYING = "deploying"
    ACTIVE = "active"
    FAILED = "failed"
    DELETING = "deleting"


class UserMode(str, Enum):
    """User mode enumeration"""
    BEGINNER = "beginner"
    EXPERT = "expert"


class ClusterConfiguration(BaseModel):
    """Cluster configuration model"""
    cluster_name: str = Field(..., description="Name of the EKS cluster")
    region: str = Field(default="us-west-2", description="AWS region")
    eks_cluster_version: str = Field(default="1.33", description="EKS cluster version")
    
    # Blueprint selection
    blueprint_id: str = Field(..., description="Selected blueprint ID")
    blueprint_config: Dict[str, Any] = Field(default_factory=dict, description="Blueprint-specific configuration")
    
    # Required tags for SCP compliance
    tags: Dict[str, str] = Field(default_factory=dict, description="AWS resource tags (required: project, owner)")
    
    # User mode
    user_mode: UserMode = Field(default=UserMode.BEGINNER, description="User mode (beginner/expert)")
    
    # Advanced configuration (expert mode)
    advanced_config: Optional[Dict[str, Any]] = Field(None, description="Advanced configuration options")
    
    # Metadata
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    @field_validator('tags')
    @classmethod
    def validate_required_tags(cls, v):
        """Validate that required tags are present"""
        required_tags = ['project', 'owner']
        missing = [tag for tag in required_tags if tag not in v or not v[tag]]
        if missing:
            raise ValueError(f'Required tags are missing: {", ".join(missing)}. These tags are required by AWS SCP.')
        return v
    
    @field_validator('cluster_name', mode='before')
    @classmethod
    def preprocess_cluster_name(cls, v):
        """Preprocess cluster name: strip whitespace"""
        if isinstance(v, str):
            return v.strip()
        return v
    
    @field_validator('cluster_name')
    @classmethod
    def validate_cluster_name(cls, v):
        """Validate cluster name format"""
        if not v or len(v) < 3:
            raise ValueError('Cluster name must be at least 3 characters')
        if not v.replace('-', '').replace('_', '').isalnum():
            raise ValueError('Cluster name can only contain alphanumeric characters, hyphens, and underscores')
        return v.lower()
    
    @field_validator('eks_cluster_version')
    @classmethod
    def validate_eks_version(cls, v):
        """Validate EKS version format"""
        # Basic validation for EKS version format (e.g., "1.33")
        parts = v.split('.')
        if len(parts) != 2:
            raise ValueError('EKS version must be in format X.Y (e.g., 1.33)')
        try:
            int(parts[0])
            int(parts[1])
        except ValueError:
            raise ValueError('EKS version must be numeric')
        return v


class ConfigurationValidationResult(BaseModel):
    """Result of configuration validation"""
    valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    missing_required: List[str] = Field(default_factory=list)


class TerraformConfig(BaseModel):
    """Terraform configuration output"""
    tfvars_content: str
    tfvars_file_path: str
    terraform_workspace: str
    blueprint_id: str
    cluster_name: str

