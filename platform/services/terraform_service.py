"""
Terraform Service - Generates Terraform configuration files
"""
import os
import shutil
from pathlib import Path
from typing import Dict, Any
from models.cluster_config import ClusterConfiguration, TerraformConfig
from config import settings


class TerraformConfigGenerator:
    """Generates Terraform configuration files from cluster configuration"""
    
    def __init__(self):
        self.workspace_base = settings.terraform_workspace_dir
        os.makedirs(self.workspace_base, exist_ok=True)
    
    def generate_tfvars(
        self,
        config: ClusterConfiguration,
        blueprint_terraform_path: str
    ) -> TerraformConfig:
        """Generate .tfvars file from cluster configuration"""
        workspace_name = f"{config.cluster_name}-{config.region}"
        workspace_path = os.path.join(self.workspace_base, workspace_name)
        os.makedirs(workspace_path, exist_ok=True)
        
        # Copy terraform files to workspace
        terraform_dir = os.path.join(workspace_path, "terraform")
        if os.path.exists(terraform_dir):
            shutil.rmtree(terraform_dir)
        
        # Copy base terraform files
        base_tf_path = os.path.join(settings.aioneks_repo_path, "infra", "base", "terraform")
        if os.path.exists(base_tf_path):
            shutil.copytree(base_tf_path, terraform_dir)
        
        # Copy blueprint-specific terraform files if different from base
        if blueprint_terraform_path != base_tf_path and os.path.exists(blueprint_terraform_path):
            # Merge blueprint-specific files
            for item in os.listdir(blueprint_terraform_path):
                src = os.path.join(blueprint_terraform_path, item)
                dst = os.path.join(terraform_dir, item)
                if os.path.isfile(src):
                    shutil.copy2(src, dst)
                elif os.path.isdir(src) and not os.path.exists(dst):
                    shutil.copytree(src, dst)
        
        # Generate blueprint.tfvars
        tfvars_content = self._generate_tfvars_content(config)
        tfvars_path = os.path.join(terraform_dir, "blueprint.tfvars")
        
        with open(tfvars_path, 'w') as f:
            f.write(tfvars_content)
        
        return TerraformConfig(
            tfvars_content=tfvars_content,
            tfvars_file_path=tfvars_path,
            terraform_workspace=workspace_path,
            blueprint_id=config.blueprint_id,
            cluster_name=config.cluster_name
        )
    
    def _generate_tfvars_content(self, config: ClusterConfiguration) -> str:
        """Generate the content of blueprint.tfvars file"""
        lines = []
        
        # Basic configuration
        lines.append(f'name = "{config.cluster_name}"')
        lines.append(f'region = "{config.region}"')
        lines.append(f'eks_cluster_version = "{config.eks_cluster_version}"')
        lines.append("")
        
        # Required tags (SCP compliance)
        if config.tags:
            lines.append("# Required Tags (SCP Compliance)")
            lines.append("tags = {")
            for key, value in sorted(config.tags.items()):
                escaped_value = value.replace('"', '\\"')
                lines.append(f'  {key} = "{escaped_value}"')
            lines.append("}")
            lines.append("")
        
        # Blueprint-specific configuration
        for key, value in config.blueprint_config.items():
            if value is None:
                continue
            
            if isinstance(value, str):
                # Escape quotes in strings
                escaped_value = value.replace('"', '\\"')
                lines.append(f'{key} = "{escaped_value}"')
            elif isinstance(value, bool):
                lines.append(f'{key} = {str(value).lower()}')
            elif isinstance(value, (int, float)):
                lines.append(f'{key} = {value}')
            elif isinstance(value, list):
                # Format list
                list_str = ", ".join([f'"{v}"' if isinstance(v, str) else str(v) for v in value])
                lines.append(f'{key} = [{list_str}]')
            elif isinstance(value, dict):
                # Format map
                lines.append(f'{key} = {{')
                for k, v in value.items():
                    if isinstance(v, str):
                        lines.append(f'  {k} = "{v}"')
                    elif isinstance(v, bool):
                        lines.append(f'  {k} = {str(v).lower()}')
                    else:
                        lines.append(f'  {k} = {v}')
                lines.append('}')
            else:
                lines.append(f'{key} = "{value}"')
        
        # Advanced configuration (expert mode)
        if config.advanced_config:
            lines.append("")
            lines.append("# Advanced Configuration")
            for key, value in config.advanced_config.items():
                if isinstance(value, str):
                    lines.append(f'{key} = "{value}"')
                elif isinstance(value, bool):
                    lines.append(f'{key} = {str(value).lower()}')
                else:
                    lines.append(f'{key} = {value}')
        
        return "\n".join(lines)
    
    def get_terraform_preview(self, config: ClusterConfiguration) -> str:
        """Get a preview of the Terraform configuration that will be generated"""
        preview_lines = []
        
        # Header
        preview_lines.append("=" * 80)
        preview_lines.append("TERRAFORM CONFIGURATION PREVIEW")
        preview_lines.append("=" * 80)
        preview_lines.append("")
        preview_lines.append(f"Cluster Name: {config.cluster_name}")
        preview_lines.append(f"Region: {config.region}")
        preview_lines.append(f"EKS Version: {config.eks_cluster_version}")
        preview_lines.append(f"Blueprint: {config.blueprint_id}")
        preview_lines.append("")
        
        # Configuration Summary
        preview_lines.append("-" * 80)
        preview_lines.append("CONFIGURATION SUMMARY")
        preview_lines.append("-" * 80)
        preview_lines.append("")
        
        # Basic settings
        preview_lines.append("Basic Settings:")
        preview_lines.append(f"  - Cluster Name: {config.cluster_name}")
        preview_lines.append(f"  - AWS Region: {config.region}")
        preview_lines.append(f"  - EKS Cluster Version: {config.eks_cluster_version}")
        preview_lines.append("")
        
        # Tags (SCP compliance)
        if config.tags:
            preview_lines.append("Required Tags (SCP Compliance):")
            for key, value in sorted(config.tags.items()):
                display_value = value if len(value) <= 60 else value[:57] + "..."
                preview_lines.append(f"  - {key}: {display_value}")
            preview_lines.append("")
        
        # Blueprint configuration
        if config.blueprint_config:
            preview_lines.append("Blueprint Configuration:")
            for key, value in sorted(config.blueprint_config.items()):
                if isinstance(value, bool):
                    preview_lines.append(f"  - {key}: {value}")
                elif isinstance(value, (int, float)):
                    preview_lines.append(f"  - {key}: {value}")
                elif isinstance(value, str):
                    # Truncate long strings
                    display_value = value if len(value) <= 60 else value[:57] + "..."
                    preview_lines.append(f"  - {key}: {display_value}")
                elif isinstance(value, list):
                    preview_lines.append(f"  - {key}: [{len(value)} items]")
                elif isinstance(value, dict):
                    preview_lines.append(f"  - {key}: {{ {len(value)} keys }}")
                else:
                    preview_lines.append(f"  - {key}: {value}")
            preview_lines.append("")
        
        # Advanced configuration
        if config.advanced_config:
            preview_lines.append("Advanced Configuration:")
            for key, value in sorted(config.advanced_config.items()):
                preview_lines.append(f"  - {key}: {value}")
            preview_lines.append("")
        
        # Generated .tfvars file
        preview_lines.append("-" * 80)
        preview_lines.append("GENERATED blueprint.tfvars FILE")
        preview_lines.append("-" * 80)
        preview_lines.append("")
        preview_lines.append("# This file will be generated and used by Terraform")
        preview_lines.append("")
        preview_lines.append(self._generate_tfvars_content(config))
        preview_lines.append("")
        
        # Resources that will be created (summary)
        preview_lines.append("-" * 80)
        preview_lines.append("EXPECTED RESOURCES")
        preview_lines.append("-" * 80)
        preview_lines.append("")
        preview_lines.append("The following AWS resources will be created:")
        preview_lines.append("")
        preview_lines.append("  Core Infrastructure:")
        preview_lines.append("    - EKS Cluster")
        preview_lines.append("    - VPC with subnets (public and private)")
        preview_lines.append("    - Internet Gateway")
        preview_lines.append("    - NAT Gateway(s)")
        preview_lines.append("    - Route Tables")
        preview_lines.append("    - Security Groups")
        preview_lines.append("")
        
        # Add blueprint-specific resources based on configuration
        if config.blueprint_config.get("enable_jupyterhub") or config.blueprint_config.get("enable_jupyterhub") == True:
            preview_lines.append("  ML/AI Components:")
            preview_lines.append("    - JupyterHub deployment")
        
        if config.blueprint_config.get("enable_mlflow_tracking") or config.blueprint_config.get("enable_mlflow_tracking") == True:
            if "ML/AI Components:" not in "\n".join(preview_lines[-5:]):
                preview_lines.append("  ML/AI Components:")
            preview_lines.append("    - MLflow tracking server")
        
        if config.blueprint_config.get("enable_kuberay_operator") or config.blueprint_config.get("enable_kuberay_operator") == True:
            if "ML/AI Components:" not in "\n".join(preview_lines[-5:]):
                preview_lines.append("  ML/AI Components:")
            preview_lines.append("    - KubeRay operator")
        
        if config.blueprint_config.get("enable_karpenter") or config.blueprint_config.get("enable_karpenter") == True:
            preview_lines.append("  Autoscaling:")
            preview_lines.append("    - Karpenter node autoscaler")
        
        if config.blueprint_config.get("enable_kube_prometheus_stack") or config.blueprint_config.get("enable_kube_prometheus_stack") == True:
            preview_lines.append("  Monitoring:")
            preview_lines.append("    - Prometheus stack")
            preview_lines.append("    - Grafana dashboards")
        
        if config.blueprint_config.get("enable_s3_models_storage") or config.blueprint_config.get("enable_s3_models_storage") == True:
            preview_lines.append("  Storage:")
            preview_lines.append("    - S3 bucket for model artifacts")
        
        preview_lines.append("")
        preview_lines.append("  Additional Resources:")
        preview_lines.append("    - IAM roles and policies")
        preview_lines.append("    - EC2 instances (node groups)")
        preview_lines.append("    - Load balancers (if configured)")
        preview_lines.append("")
        
        # File structure
        preview_lines.append("-" * 80)
        preview_lines.append("TERRAFORM FILE STRUCTURE")
        preview_lines.append("-" * 80)
        preview_lines.append("")
        preview_lines.append("terraform/")
        preview_lines.append("  ├── main.tf              # Main Terraform configuration")
        preview_lines.append("  ├── variables.tf         # Variable definitions")
        preview_lines.append("  ├── outputs.tf           # Output definitions")
        preview_lines.append("  ├── blueprint.tfvars     # Generated variable values (this file)")
        preview_lines.append("  └── [blueprint-specific files]")
        preview_lines.append("")
        
        # Notes
        preview_lines.append("-" * 80)
        preview_lines.append("NOTES")
        preview_lines.append("-" * 80)
        preview_lines.append("")
        preview_lines.append("- This preview shows the configuration that will be applied")
        preview_lines.append("- Actual Terraform files are managed by the AIonEKS blueprint")
        preview_lines.append("- The blueprint.tfvars file contains your customizations")
        preview_lines.append("- Review all values before deploying")
        preview_lines.append("")
        preview_lines.append("=" * 80)
        
        return "\n".join(preview_lines)
    
    def cleanup_workspace(self, workspace_name: str):
        """Clean up a terraform workspace"""
        workspace_path = os.path.join(self.workspace_base, workspace_name)
        if os.path.exists(workspace_path):
            shutil.rmtree(workspace_path)

