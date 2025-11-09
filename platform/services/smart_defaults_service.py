"""
Smart Defaults Service - Applies intelligent defaults for beginner mode
"""
from typing import Dict, Any
from models.blueprint import BlueprintDefinition
from config import settings


class SmartDefaultsService:
    """Service for applying smart defaults to configurations"""
    
    def apply_smart_defaults(
        self,
        blueprint: BlueprintDefinition,
        user_input: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply smart defaults to user input based on blueprint"""
        result = user_input.copy()
        
        # Apply blueprint-specific smart defaults
        if blueprint.smart_defaults:
            for key, value in blueprint.smart_defaults.items():
                if key not in result:
                    result[key] = value
        
        # Apply general smart defaults
        if "region" not in result:
            result["region"] = settings.aws_region
        
        if "eks_cluster_version" not in result:
            result["eks_cluster_version"] = "1.33"
        
        # Apply defaults based on blueprint type
        if blueprint.metadata.type.value == "inference":
            result = self._apply_inference_defaults(result, blueprint)
        elif blueprint.metadata.type.value == "training":
            result = self._apply_training_defaults(result, blueprint)
        elif blueprint.metadata.type.value == "full_stack":
            result = self._apply_full_stack_defaults(result, blueprint)
        
        return result
    
    def _apply_inference_defaults(
        self,
        config: Dict[str, Any],
        blueprint: BlueprintDefinition
    ) -> Dict[str, Any]:
        """Apply defaults for inference blueprints"""
        # Enable required addons for inference
        if "enable_kuberay_operator" not in config:
            config["enable_kuberay_operator"] = True
        
        if "enable_aws_load_balancer_controller" not in config:
            config["enable_aws_load_balancer_controller"] = True
        
        if "enable_ingress_nginx" not in config:
            config["enable_ingress_nginx"] = True
        
        # Set instance type if not specified
        if "instance_type" not in config:
            config["instance_type"] = "g5.xlarge"
        
        return config
    
    def _apply_training_defaults(
        self,
        config: Dict[str, Any],
        blueprint: BlueprintDefinition
    ) -> Dict[str, Any]:
        """Apply defaults for training blueprints"""
        # Enable required addons for training
        if "enable_jupyterhub" not in config:
            config["enable_jupyterhub"] = True
        
        if "enable_mlflow_tracking" not in config:
            config["enable_mlflow_tracking"] = True
        
        if "enable_kuberay_operator" not in config:
            config["enable_kuberay_operator"] = True
        
        return config
    
    def _apply_full_stack_defaults(
        self,
        config: Dict[str, Any],
        blueprint: BlueprintDefinition
    ) -> Dict[str, Any]:
        """Apply defaults for full stack blueprints"""
        # Enable all major components
        defaults = {
            "enable_jupyterhub": True,
            "enable_mlflow_tracking": True,
            "enable_kuberay_operator": True,
            "enable_argo_workflows": True,
            "enable_ai_ml_observability_stack": True,
            "enable_aws_load_balancer_controller": True,
            "enable_ingress_nginx": True
        }
        
        for key, value in defaults.items():
            if key not in config:
                config[key] = value
        
        return config

