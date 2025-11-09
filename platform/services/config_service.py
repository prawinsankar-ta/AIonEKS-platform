"""
Configuration Service - Generates and validates cluster configurations
"""
from typing import Dict, Any, List, Optional
from models.cluster_config import (
    ClusterConfiguration,
    ConfigurationValidationResult,
    UserMode
)
from models.blueprint import BlueprintDefinition, ParameterDefinition, ParameterType
from services.blueprint_service import get_blueprint_registry
from services.smart_defaults_service import SmartDefaultsService


class ConfigurationValidator:
    """Validates cluster configurations"""
    
    @staticmethod
    def validate_configuration(
        config: ClusterConfiguration,
        blueprint: BlueprintDefinition
    ) -> ConfigurationValidationResult:
        """Validate a cluster configuration against blueprint requirements"""
        errors = []
        warnings = []
        missing_required = []
        
        # Validate required parameters
        for param in blueprint.parameters:
            if param.required:
                param_value = config.blueprint_config.get(param.name)
                if param_value is None:
                    missing_required.append(param.name)
                else:
                    # Type validation
                    type_error = ConfigurationValidator._validate_parameter_type(
                        param, param_value
                    )
                    if type_error:
                        errors.append(f"{param.name}: {type_error}")
        
        # Validate cluster configuration
        if not config.cluster_name:
            errors.append("Cluster name is required")
        
        if not config.region:
            errors.append("Region is required")
        
        # Check for dependency requirements
        for dep in blueprint.dependencies:
            if dep.required:
                warnings.append(f"Blueprint requires dependency: {dep.blueprint_id}")
        
        return ConfigurationValidationResult(
            valid=len(errors) == 0 and len(missing_required) == 0,
            errors=errors,
            warnings=warnings,
            missing_required=missing_required
        )
    
    @staticmethod
    def _validate_parameter_type(param: ParameterDefinition, value: Any) -> Optional[str]:
        """Validate parameter value type"""
        if param.type == ParameterType.STRING and not isinstance(value, str):
            return f"Expected string, got {type(value).__name__}"
        elif param.type == ParameterType.NUMBER:
            if not isinstance(value, (int, float)):
                return f"Expected number, got {type(value).__name__}"
        elif param.type == ParameterType.BOOLEAN and not isinstance(value, bool):
            return f"Expected boolean, got {type(value).__name__}"
        elif param.type == ParameterType.LIST and not isinstance(value, list):
            return f"Expected list, got {type(value).__name__}"
        elif param.type == ParameterType.MAP and not isinstance(value, dict):
            return f"Expected map/dict, got {type(value).__name__}"
        
        # Additional validation rules
        if param.validation:
            if "enum" in param.validation:
                if value not in param.validation["enum"]:
                    return f"Value must be one of: {', '.join(param.validation['enum'])}"
            if "min" in param.validation and isinstance(value, (int, float)):
                if value < param.validation["min"]:
                    return f"Value must be >= {param.validation['min']}"
            if "max" in param.validation and isinstance(value, (int, float)):
                if value > param.validation["max"]:
                    return f"Value must be <= {param.validation['max']}"
        
        return None


class ConfigurationBuilder:
    """Builds cluster configurations with smart defaults"""
    
    def __init__(self):
        self.registry = get_blueprint_registry()
        self.validator = ConfigurationValidator()
        self.smart_defaults_service = SmartDefaultsService()
    
    def build_configuration(
        self,
        blueprint_id: str,
        user_input: Dict[str, Any],
        user_mode: UserMode = UserMode.BEGINNER
    ) -> ClusterConfiguration:
        """Build a complete cluster configuration from user input"""
        blueprint = self.registry.get_blueprint(blueprint_id)
        if not blueprint:
            raise ValueError(f"Blueprint {blueprint_id} not found")
        
        # Apply smart defaults for beginner mode
        if user_mode == UserMode.BEGINNER:
            user_input = self.smart_defaults_service.apply_smart_defaults(
                blueprint, user_input
            )
        
        # Merge with blueprint defaults
        blueprint_config = {}
        for param in blueprint.parameters:
            if param.name in user_input:
                blueprint_config[param.name] = user_input[param.name]
            elif param.default is not None:
                blueprint_config[param.name] = param.default
        
        # Extract cluster-level config
        cluster_name = user_input.get("cluster_name", f"{blueprint_id}-cluster")
        if isinstance(cluster_name, str):
            cluster_name = cluster_name.strip()
        region = user_input.get("region", "us-west-2")
        eks_version = user_input.get("eks_cluster_version", "1.33")
        
        # Extract tags (required for SCP compliance)
        tags = user_input.get("tags", {})
        if not isinstance(tags, dict):
            tags = {}
        
        config = ClusterConfiguration(
            cluster_name=cluster_name,
            region=region,
            eks_cluster_version=eks_version,
            blueprint_id=blueprint_id,
            blueprint_config=blueprint_config,
            tags=tags,
            user_mode=user_mode,
            advanced_config=user_input.get("advanced_config") if user_mode == UserMode.EXPERT else None
        )
        
        # Validate configuration
        validation = self.validator.validate_configuration(config, blueprint)
        if not validation.valid:
            raise ValueError(f"Configuration validation failed: {', '.join(validation.errors)}")
        
        return config
    
    def get_required_parameters(
        self,
        blueprint_id: str,
        user_mode: UserMode = UserMode.BEGINNER
    ) -> List[ParameterDefinition]:
        """Get list of required parameters for a blueprint"""
        blueprint = self.registry.get_blueprint(blueprint_id)
        if not blueprint:
            return []
        
        if user_mode == UserMode.BEGINNER:
            # Filter out hidden parameters for beginners
            return [
                p for p in blueprint.parameters
                if p.required and not p.beginner_hidden
            ]
        else:
            return [p for p in blueprint.parameters if p.required]
    
    def get_optional_parameters(
        self,
        blueprint_id: str,
        user_mode: UserMode = UserMode.BEGINNER
    ) -> List[ParameterDefinition]:
        """Get list of optional parameters for a blueprint"""
        blueprint = self.registry.get_blueprint(blueprint_id)
        if not blueprint:
            return []
        
        if user_mode == UserMode.BEGINNER:
            return [
                p for p in blueprint.parameters
                if not p.required and not p.beginner_hidden
            ]
        else:
            return [p for p in blueprint.parameters if not p.required]

