"""
Deployment Models
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class DeploymentStatus(str, Enum):
    """Deployment status enumeration"""
    PENDING = "pending"
    INITIALIZING = "initializing"
    DEPLOYING = "deploying"
    ACTIVE = "active"
    FAILED = "failed"
    DELETING = "deleting"
    DELETED = "deleted"


class Deployment(BaseModel):
    """Deployment model"""
    id: str
    cluster_name: str
    blueprint_id: str
    configuration: Dict[str, Any]
    status: DeploymentStatus = DeploymentStatus.PENDING
    terraform_workspace: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    logs: List[str] = Field(default_factory=list)
    outputs: Optional[Dict[str, Any]] = None

