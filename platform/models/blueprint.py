"""
Blueprint Data Models
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from enum import Enum


class BlueprintType(str, Enum):
    """Blueprint type enumeration"""
    INFRASTRUCTURE = "infrastructure"
    INFERENCE = "inference"
    TRAINING = "training"
    NOTEBOOK = "notebook"
    FULL_STACK = "full_stack"


class ParameterType(str, Enum):
    """Parameter type enumeration"""
    STRING = "string"
    NUMBER = "number"
    BOOLEAN = "boolean"
    LIST = "list"
    MAP = "map"


class ParameterDefinition(BaseModel):
    """Definition of a blueprint parameter"""
    name: str
    type: ParameterType
    description: str
    default: Optional[Any] = None
    required: bool = False
    sensitive: bool = False
    validation: Optional[Dict[str, Any]] = None
    ui_label: Optional[str] = None
    ui_hint: Optional[str] = None
    ui_group: Optional[str] = None  # For grouping in UI
    beginner_hidden: bool = False  # Hide from beginner mode


class BlueprintDependency(BaseModel):
    """Blueprint dependency definition"""
    blueprint_id: str
    required: bool = True
    description: Optional[str] = None


class BlueprintMetadata(BaseModel):
    """Blueprint metadata"""
    id: str
    name: str
    description: str
    type: BlueprintType
    category: Optional[str] = None
    tags: List[str] = []
    version: str = "1.0.0"
    author: Optional[str] = None
    documentation_url: Optional[str] = None


class BlueprintDefinition(BaseModel):
    """Complete blueprint definition"""
    metadata: BlueprintMetadata
    parameters: List[ParameterDefinition] = []
    dependencies: List[BlueprintDependency] = []
    terraform_path: str  # Path to terraform directory
    install_script_path: Optional[str] = None
    example_config_path: Optional[str] = None
    one_click_template: bool = False  # Is this a one-click template?
    beginner_friendly: bool = False  # Suitable for beginner mode
    smart_defaults: Optional[Dict[str, Any]] = None  # Smart defaults for beginner mode


class BlueprintInstance(BaseModel):
    """Instance of a deployed blueprint"""
    id: str
    blueprint_id: str
    cluster_name: str
    configuration: Dict[str, Any]
    status: Literal["pending", "deploying", "active", "failed", "deleting"]
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    terraform_workspace: Optional[str] = None

