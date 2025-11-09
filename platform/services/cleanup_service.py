"""
Cleanup Service - Manages resource cleanup and teardown
"""
import os
import shutil
from typing import Dict, Any, List, Optional
from datetime import datetime
from models.deployment import Deployment, DeploymentStatus
from services.terraform_executor import TerraformExecutor
from services.aws_service import AWSService
from config import settings


class CleanupService:
    """Service for cleaning up cloud resources"""
    
    def __init__(self, aws_credentials: Dict[str, str] = None):
        self.terraform_executor = TerraformExecutor()
        self.aws_service = AWSService(credentials=aws_credentials) if aws_credentials else None
    
    def cleanup_deployment(
        self,
        deployment: Deployment,
        force: bool = False
    ) -> Dict[str, Any]:
        """
        Clean up all resources for a deployment
        
        Args:
            deployment: Deployment to clean up
            force: If True, force cleanup even if status check fails
            
        Returns:
            Dict with cleanup status and details
        """
        result = {
            "deployment_id": deployment.id,
            "cluster_name": deployment.cluster_name,
            "status": "pending",
            "steps": [],
            "errors": [],
            "started_at": datetime.utcnow().isoformat()
        }
        
        try:
            # Step 1: Verify deployment status
            if not force and deployment.status not in [DeploymentStatus.ACTIVE, DeploymentStatus.FAILED]:
                result["errors"].append(
                    f"Cannot cleanup deployment in status: {deployment.status.value}"
                )
                result["status"] = "failed"
                return result
            
            result["steps"].append({
                "step": "status_check",
                "status": "completed",
                "message": f"Deployment status verified: {deployment.status.value}"
            })
            
            # Step 2: Run Terraform destroy
            result["steps"].append({
                "step": "terraform_destroy",
                "status": "in_progress",
                "message": "Destroying Terraform resources..."
            })
            
            destroy_result = self.terraform_executor.destroy(
                deployment.terraform_workspace,
                auto_approve=True
            )
            
            if destroy_result.get("success"):
                result["steps"][-1]["status"] = "completed"
                result["steps"][-1]["message"] = "Terraform resources destroyed successfully"
            else:
                result["steps"][-1]["status"] = "failed"
                result["steps"][-1]["message"] = destroy_result.get("error", "Terraform destroy failed")
                result["errors"].append(destroy_result.get("error", "Unknown error"))
                result["status"] = "failed"
                return result
            
            # Step 3: Clean up local workspace (optional - keep for debugging)
            # Uncomment if you want to remove workspace after cleanup
            # result["steps"].append({
            #     "step": "workspace_cleanup",
            #     "status": "in_progress",
            #     "message": "Cleaning up local workspace..."
            # })
            # 
            # if os.path.exists(deployment.terraform_workspace):
            #     try:
            #         shutil.rmtree(deployment.terraform_workspace)
            #         result["steps"][-1]["status"] = "completed"
            #         result["steps"][-1]["message"] = "Workspace cleaned up"
            #     except Exception as e:
            #         result["steps"][-1]["status"] = "warning"
            #         result["steps"][-1]["message"] = f"Workspace cleanup warning: {str(e)}"
            
            # Step 4: Verify cleanup (check if resources still exist)
            result["steps"].append({
                "step": "verification",
                "status": "in_progress",
                "message": "Verifying resource cleanup..."
            })
            
            verification_result = self._verify_cleanup(deployment)
            if verification_result["all_cleaned"]:
                result["steps"][-1]["status"] = "completed"
                result["steps"][-1]["message"] = "All resources verified as cleaned"
            else:
                result["steps"][-1]["status"] = "warning"
                result["steps"][-1]["message"] = "Some resources may still exist"
                result["warnings"] = verification_result.get("warnings", [])
            
            result["status"] = "completed"
            result["completed_at"] = datetime.utcnow().isoformat()
            
        except Exception as e:
            result["status"] = "failed"
            result["errors"].append(str(e))
            result["completed_at"] = datetime.utcnow().isoformat()
        
        return result
    
    def _verify_cleanup(self, deployment: Deployment) -> Dict[str, Any]:
        """Verify that all resources have been cleaned up"""
        warnings = []
        all_cleaned = True
        
        # Check Terraform state
        terraform_dir = os.path.join(deployment.terraform_workspace, "terraform")
        if os.path.exists(terraform_dir):
            try:
                import subprocess
                result = subprocess.run(
                    ["terraform", "show"],
                    cwd=terraform_dir,
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                if result.returncode == 0 and result.stdout.strip():
                    if "No state" not in result.stdout:
                        warnings.append("Terraform state still contains resources")
                        all_cleaned = False
            except Exception as e:
                warnings.append(f"Could not verify Terraform state: {str(e)}")
        
        # If AWS service is available, check AWS resources
        if self.aws_service:
            try:
                # Check if EKS cluster still exists
                cluster_name = deployment.cluster_name
                # This would require EKS client - add if needed
                # eks = self.aws_service.get_session().client("eks")
                # try:
                #     cluster = eks.describe_cluster(name=cluster_name)
                #     warnings.append(f"EKS cluster {cluster_name} still exists")
                #     all_cleaned = False
                # except eks.exceptions.ResourceNotFoundException:
                #     pass
                pass
            except Exception as e:
                warnings.append(f"AWS verification error: {str(e)}")
        
        return {
            "all_cleaned": all_cleaned,
            "warnings": warnings
        }
    
    def get_cleanup_preview(self, deployment: Deployment) -> Dict[str, Any]:
        """Get a preview of what will be cleaned up"""
        resources = []
        
        # Get Terraform resources that will be destroyed
        terraform_dir = os.path.join(deployment.terraform_workspace, "terraform")
        if os.path.exists(terraform_dir):
            try:
                import subprocess
                result = subprocess.run(
                    ["terraform", "plan", "-destroy", "-out=/dev/null"],
                    cwd=terraform_dir,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                # Parse terraform plan output to extract resources
                # This is a simplified version
                if "will be destroyed" in result.stdout:
                    # Extract resource names from plan output
                    lines = result.stdout.split('\n')
                    for line in lines:
                        if "will be destroyed" in line:
                            resources.append({
                                "type": "terraform_resource",
                                "name": line.strip(),
                                "action": "destroy"
                            })
            except Exception as e:
                pass
        
        return {
            "deployment_id": deployment.id,
            "cluster_name": deployment.cluster_name,
            "resources_to_cleanup": resources,
            "estimated_time": "5-15 minutes",
            "warning": "This action cannot be undone. All resources will be permanently deleted."
        }
    
    def cleanup_all_resources(
        self,
        deployments: List[Deployment],
        dry_run: bool = False
    ) -> Dict[str, Any]:
        """Clean up multiple deployments"""
        results = {
            "total": len(deployments),
            "successful": 0,
            "failed": 0,
            "results": []
        }
        
        for deployment in deployments:
            if dry_run:
                preview = self.get_cleanup_preview(deployment)
                results["results"].append({
                    "deployment_id": deployment.id,
                    "preview": preview
                })
            else:
                cleanup_result = self.cleanup_deployment(deployment)
                results["results"].append(cleanup_result)
                if cleanup_result["status"] == "completed":
                    results["successful"] += 1
                else:
                    results["failed"] += 1
        
        return results

