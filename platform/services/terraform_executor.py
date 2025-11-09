"""
Terraform Executor - Executes Terraform commands
"""
import subprocess
import os
from typing import Optional, List, Dict, Any
from models.deployment import Deployment


class TerraformExecutor:
    """Executes Terraform commands in isolated environments"""
    
    @staticmethod
    def init(workspace_path: str, upgrade: bool = True) -> Dict[str, Any]:
        """Initialize Terraform workspace"""
        terraform_dir = os.path.join(workspace_path, "terraform")
        
        cmd = ["terraform", "init"]
        if upgrade:
            cmd.append("-upgrade")
        
        try:
            result = subprocess.run(
                cmd,
                cwd=terraform_dir,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "Terraform init timed out"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    @staticmethod
    def apply(workspace_path: str, auto_approve: bool = True) -> Dict[str, Any]:
        """Apply Terraform configuration"""
        terraform_dir = os.path.join(workspace_path, "terraform")
        
        cmd = ["terraform", "apply"]
        if auto_approve:
            cmd.append("-auto-approve")
        
        try:
            process = subprocess.Popen(
                cmd,
                cwd=terraform_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            
            # Stream output
            output_lines = []
            for line in process.stdout:
                output_lines.append(line.strip())
            
            process.wait()
            
            return {
                "success": process.returncode == 0,
                "output": "\n".join(output_lines),
                "returncode": process.returncode
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    @staticmethod
    def destroy(workspace_path: str, auto_approve: bool = True) -> Dict[str, Any]:
        """Destroy Terraform resources"""
        terraform_dir = os.path.join(workspace_path, "terraform")
        
        cmd = ["terraform", "destroy"]
        if auto_approve:
            cmd.append("-auto-approve")
        
        try:
            result = subprocess.run(
                cmd,
                cwd=terraform_dir,
                capture_output=True,
                text=True,
                timeout=1800  # 30 minutes
            )
            
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "Terraform destroy timed out"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    @staticmethod
    def get_outputs(workspace_path: str) -> Dict[str, Any]:
        """Get Terraform outputs"""
        terraform_dir = os.path.join(workspace_path, "terraform")
        
        try:
            result = subprocess.run(
                ["terraform", "output", "-json"],
                cwd=terraform_dir,
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                import json
                return json.loads(result.stdout)
            else:
                return {}
        except Exception as e:
            return {}

