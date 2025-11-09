"""
Deployment Service - Orchestrates cluster deployments
"""
import os
import subprocess
import uuid
from typing import Optional, Dict, Any
from datetime import datetime
from models.deployment import Deployment, DeploymentStatus
from models.cluster_config import ClusterConfiguration
from services.terraform_service import TerraformConfigGenerator
from services.blueprint_service import get_blueprint_registry


class DeploymentService:
    """Service for managing cluster deployments"""
    
    def __init__(self):
        self.terraform_gen = TerraformConfigGenerator()
        self.registry = get_blueprint_registry()
    
    def create_deployment(
        self,
        config: ClusterConfiguration
    ) -> Deployment:
        """Create a new deployment"""
        blueprint = self.registry.get_blueprint(config.blueprint_id)
        if not blueprint:
            raise ValueError(f"Blueprint {config.blueprint_id} not found")
        
        # Generate Terraform configuration
        terraform_config = self.terraform_gen.generate_tfvars(
            config,
            blueprint.terraform_path
        )
        
        deployment = Deployment(
            id=str(uuid.uuid4()),
            cluster_name=config.cluster_name,
            blueprint_id=config.blueprint_id,
            configuration=config.dict(),
            status=DeploymentStatus.PENDING,
            terraform_workspace=terraform_config.terraform_workspace
        )
        
        return deployment
    
    def start_deployment(self, deployment: Deployment) -> Deployment:
        """Start a deployment"""
        deployment.status = DeploymentStatus.INITIALIZING
        deployment.started_at = datetime.utcnow()
        deployment.updated_at = datetime.utcnow()
        
        # Initialize Terraform
        try:
            self._run_terraform_command(deployment, "init")
            deployment.status = DeploymentStatus.DEPLOYING
            deployment.updated_at = datetime.utcnow()
        except Exception as e:
            deployment.status = DeploymentStatus.FAILED
            deployment.error_message = str(e)
            deployment.updated_at = datetime.utcnow()
        
        return deployment
    
    def deploy(self, deployment: Deployment) -> Deployment:
        """Execute Terraform apply"""
        try:
            self._run_terraform_command(deployment, "apply", auto_approve=True)
            deployment.status = DeploymentStatus.ACTIVE
            deployment.completed_at = datetime.utcnow()
            deployment.updated_at = datetime.utcnow()
            
            # Get outputs
            deployment.outputs = self._get_terraform_outputs(deployment)
        except Exception as e:
            deployment.status = DeploymentStatus.FAILED
            deployment.error_message = str(e)
            deployment.updated_at = datetime.utcnow()
        
        return deployment
    
    def delete_deployment(self, deployment: Deployment) -> Deployment:
        """Delete a deployment"""
        deployment.status = DeploymentStatus.DELETING
        deployment.updated_at = datetime.utcnow()
        
        try:
            self._run_terraform_command(deployment, "destroy", auto_approve=True)
            deployment.status = DeploymentStatus.DELETED
            deployment.updated_at = datetime.utcnow()
        except Exception as e:
            deployment.status = DeploymentStatus.FAILED
            deployment.error_message = str(e)
            deployment.updated_at = datetime.utcnow()
        
        return deployment
    
    def get_deployment_status(self, deployment: Deployment) -> DeploymentStatus:
        """Get current deployment status"""
        # Check Terraform state
        terraform_dir = os.path.join(deployment.terraform_workspace, "terraform")
        if not os.path.exists(terraform_dir):
            return DeploymentStatus.PENDING
        
        # Check if resources exist
        try:
            result = self._run_terraform_command(deployment, "show", capture_output=True)
            if result and "No state" not in result:
                return DeploymentStatus.ACTIVE
            else:
                return DeploymentStatus.PENDING
        except:
            return deployment.status
    
    def _run_terraform_command(
        self,
        deployment: Deployment,
        command: str,
        auto_approve: bool = False,
        capture_output: bool = False
    ) -> Optional[str]:
        """Run a Terraform command"""
        terraform_dir = os.path.join(deployment.terraform_workspace, "terraform")
        
        if not os.path.exists(terraform_dir):
            raise ValueError(f"Terraform directory not found: {terraform_dir}")
        
        cmd = ["terraform", command]
        
        if auto_approve and command in ["apply", "destroy"]:
            cmd.append("-auto-approve")
        
        if command == "init":
            cmd.append("-upgrade")
        
        process = subprocess.Popen(
            cmd,
            cwd=terraform_dir,
            stdout=subprocess.PIPE if capture_output else None,
            stderr=subprocess.PIPE if capture_output else subprocess.STDOUT,
            text=True
        )
        
        if capture_output:
            stdout, stderr = process.communicate()
            if process.returncode != 0:
                raise Exception(f"Terraform command failed: {stderr}")
            return stdout
        else:
            # Stream output to deployment logs
            for line in process.stdout or []:
                deployment.logs.append(line.strip())
            process.wait()
            if process.returncode != 0:
                raise Exception("Terraform command failed")
            return None
    
    def _get_terraform_outputs(self, deployment: Deployment) -> Dict[str, Any]:
        """Get Terraform outputs"""
        try:
            terraform_dir = os.path.join(deployment.terraform_workspace, "terraform")
            result = subprocess.run(
                ["terraform", "output", "-json"],
                cwd=terraform_dir,
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                import json
                return json.loads(result.stdout)
        except:
            pass
        return {}

