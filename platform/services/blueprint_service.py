"""
Blueprint Service - Manages blueprint definitions and registry
"""
import os
import json
import yaml
import re
from pathlib import Path
from typing import List, Optional, Dict, Any
from models.blueprint import (
    BlueprintDefinition,
    BlueprintMetadata,
    BlueprintType,
    ParameterDefinition,
    ParameterType,
    BlueprintDependency
)
from config import settings


class BlueprintParser:
    """Parser for extracting blueprint information from Terraform files"""
    
    @staticmethod
    def parse_terraform_variables(tf_file_path: str) -> List[ParameterDefinition]:
        """Parse Terraform variables.tf file to extract parameter definitions"""
        parameters = []
        
        if not os.path.exists(tf_file_path):
            return parameters
        
        with open(tf_file_path, 'r') as f:
            content = f.read()
        
        # Pattern to match variable blocks
        variable_pattern = r'variable\s+"([^"]+)"\s*\{([^}]+)\}'
        matches = re.finditer(variable_pattern, content, re.DOTALL)
        
        for match in matches:
            var_name = match.group(1)
            var_block = match.group(2)
            
            # Extract description
            desc_match = re.search(r'description\s*=\s*["\']([^"\']+)["\']', var_block)
            description = desc_match.group(1) if desc_match else f"Parameter {var_name}"
            
            # Extract type
            type_match = re.search(r'type\s*=\s*(\w+)', var_block)
            tf_type = type_match.group(1) if type_match else "string"
            
            # Extract default
            default_match = re.search(r'default\s*=\s*([^\n]+)', var_block)
            default_value = None
            if default_match:
                default_str = default_match.group(1).strip()
                # Try to parse the default value
                try:
                    if default_str.startswith('"') or default_str.startswith("'"):
                        default_value = default_str.strip('"\'')
                    elif default_str in ['true', 'false']:
                        default_value = default_str == 'true'
                    elif default_str.replace('.', '').isdigit():
                        default_value = float(default_str) if '.' in default_str else int(default_str)
                except:
                    default_value = default_str
            
            # Extract sensitive flag
            sensitive_match = re.search(r'sensitive\s*=\s*(true|false)', var_block)
            sensitive = sensitive_match.group(1) == 'true' if sensitive_match else False
            
            # Map Terraform types to our ParameterType
            param_type = ParameterType.STRING
            if tf_type in ['number', 'float']:
                param_type = ParameterType.NUMBER
            elif tf_type == 'bool':
                param_type = ParameterType.BOOLEAN
            elif tf_type in ['list', 'list(string)', 'list(number)']:
                param_type = ParameterType.LIST
            elif tf_type in ['map', 'map(string)']:
                param_type = ParameterType.MAP
            
            # Determine if required (no default value)
            required = default_value is None
            
            parameters.append(ParameterDefinition(
                name=var_name,
                type=param_type,
                description=description,
                default=default_value,
                required=required,
                sensitive=sensitive,
                beginner_hidden=sensitive or var_name.startswith('enable_')  # Hide sensitive and enable flags from beginners
            ))
        
        return parameters
    
    @staticmethod
    def parse_blueprint_tfvars(tfvars_path: str) -> Dict[str, Any]:
        """Parse blueprint.tfvars to extract example configuration"""
        if not os.path.exists(tfvars_path):
            return {}
        
        config = {}
        with open(tfvars_path, 'r') as f:
            content = f.read()
        
        # Simple HCL parser for tfvars
        # Match key = value patterns
        pattern = r'(\w+)\s*=\s*([^\n#]+)'
        matches = re.finditer(pattern, content)
        
        for match in matches:
            key = match.group(1).strip()
            value = match.group(2).strip().strip('"').strip("'")
            
            # Try to parse value
            if value.lower() == 'true':
                config[key] = True
            elif value.lower() == 'false':
                config[key] = False
            elif value.replace('.', '').isdigit():
                config[key] = float(value) if '.' in value else int(value)
            else:
                config[key] = value
        
        return config


class BlueprintRegistry:
    """Registry for managing blueprint definitions"""
    
    def __init__(self, aioneks_path: str = None):
        self.aioneks_path = aioneks_path or settings.aioneks_repo_path
        self.blueprints: Dict[str, BlueprintDefinition] = {}
        self.parser = BlueprintParser()
        self._load_blueprints()
    
    def _load_blueprints(self):
        """Load all blueprints from AIonEKS repository"""
        infra_path = os.path.join(self.aioneks_path, "infra")
        
        if not os.path.exists(infra_path):
            return
        
        # Scan infrastructure directories
        for item in os.listdir(infra_path):
            item_path = os.path.join(infra_path, item)
            if os.path.isdir(item_path) and not item.startswith('.'):
                blueprint = self._load_blueprint_from_directory(item, item_path)
                if blueprint:
                    self.blueprints[blueprint.metadata.id] = blueprint
        
        # Load one-click templates
        templates_path = os.path.join(os.path.dirname(__file__), "..", "blueprints", "templates")
        if os.path.exists(templates_path):
            for template_file in os.listdir(templates_path):
                if template_file.endswith('.json'):
                    template_path = os.path.join(templates_path, template_file)
                    blueprint = self._load_blueprint_from_json(template_path)
                    if blueprint:
                        self.blueprints[blueprint.metadata.id] = blueprint
    
    def _load_blueprint_from_directory(self, blueprint_id: str, directory_path: str) -> Optional[BlueprintDefinition]:
        """Load blueprint definition from a directory"""
        terraform_path = os.path.join(directory_path, "terraform")
        
        if not os.path.exists(terraform_path):
            return None
        
        # Find variables.tf
        variables_tf = os.path.join(terraform_path, "variables.tf")
        if not os.path.exists(variables_tf):
            # Try base terraform directory
            base_tf = os.path.join(self.aioneks_path, "infra", "base", "terraform", "variables.tf")
            if os.path.exists(base_tf):
                variables_tf = base_tf
        
        # Parse parameters
        parameters = self.parser.parse_terraform_variables(variables_tf)
        
        # Find example config
        example_config = None
        tfvars_path = os.path.join(terraform_path, "blueprint.tfvars")
        if os.path.exists(tfvars_path):
            example_config = self.parser.parse_blueprint_tfvars(tfvars_path)
        
        # Find install script
        install_script = None
        install_path = os.path.join(directory_path, "install.sh")
        if os.path.exists(install_path):
            install_script = install_path
        
        # Determine blueprint type
        blueprint_type = BlueprintType.INFRASTRUCTURE
        if "inference" in blueprint_id.lower() or "nim" in blueprint_id.lower():
            blueprint_type = BlueprintType.INFERENCE
        elif "training" in blueprint_id.lower() or "trainium" in blueprint_id.lower():
            blueprint_type = BlueprintType.TRAINING
        elif "jupyter" in blueprint_id.lower():
            blueprint_type = BlueprintType.NOTEBOOK
        
        # Create metadata
        metadata = BlueprintMetadata(
            id=blueprint_id,
            name=blueprint_id.replace("-", " ").title(),
            description=f"AIonEKS blueprint: {blueprint_id}",
            type=blueprint_type,
            category=os.path.basename(os.path.dirname(directory_path)),
            tags=[blueprint_id]
        )
        
        return BlueprintDefinition(
            metadata=metadata,
            parameters=parameters,
            terraform_path=terraform_path,
            install_script_path=install_script,
            example_config_path=tfvars_path if example_config else None,
            beginner_friendly=blueprint_id in ["base", "jupyterhub", "mlflow"]
        )
    
    def _load_blueprint_from_json(self, json_path: str) -> Optional[BlueprintDefinition]:
        """Load blueprint definition from JSON file"""
        try:
            with open(json_path, 'r') as f:
                data = json.load(f)
            
            metadata_data = data.get("metadata", {})
            metadata = BlueprintMetadata(**metadata_data)
            
            parameters = [
                ParameterDefinition(**p) for p in data.get("parameters", [])
            ]
            
            dependencies = [
                BlueprintDependency(**d) for d in data.get("dependencies", [])
            ]
            
            return BlueprintDefinition(
                metadata=metadata,
                parameters=parameters,
                dependencies=dependencies,
                terraform_path=data.get("terraform_path", ""),
                install_script_path=data.get("install_script_path"),
                example_config_path=data.get("example_config_path"),
                one_click_template=data.get("one_click_template", False),
                beginner_friendly=data.get("beginner_friendly", False),
                smart_defaults=data.get("smart_defaults")
            )
        except Exception as e:
            print(f"Error loading blueprint from {json_path}: {e}")
            return None
    
    def get_blueprint(self, blueprint_id: str) -> Optional[BlueprintDefinition]:
        """Get a blueprint by ID"""
        return self.blueprints.get(blueprint_id)
    
    def list_blueprints(self, blueprint_type: Optional[BlueprintType] = None, 
                       beginner_friendly: Optional[bool] = None) -> List[BlueprintDefinition]:
        """List all blueprints, optionally filtered"""
        blueprints = list(self.blueprints.values())
        
        if blueprint_type:
            blueprints = [b for b in blueprints if b.metadata.type == blueprint_type]
        
        if beginner_friendly is not None:
            blueprints = [b for b in blueprints if b.beginner_friendly == beginner_friendly]
        
        return blueprints
    
    def get_one_click_templates(self) -> List[BlueprintDefinition]:
        """Get all one-click templates"""
        return [b for b in self.blueprints.values() if b.one_click_template]


# Global registry instance
_registry: Optional[BlueprintRegistry] = None


def get_blueprint_registry() -> BlueprintRegistry:
    """Get the global blueprint registry instance"""
    global _registry
    if _registry is None:
        _registry = BlueprintRegistry()
    return _registry

