"""
Deployment API endpoints
"""
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from typing import List, Optional
from api.auth import get_current_session
from auth.session_manager import Session
from datetime import datetime
from models.deployment import Deployment, DeploymentStatus
from models.cluster_config import ClusterConfiguration
from services.deployment_service import DeploymentService
from services.config_service import ConfigurationBuilder
from services.blueprint_service import get_blueprint_registry

router = APIRouter(prefix="/api/deployments", tags=["deployments"])

# In-memory storage (will be replaced with database)
_deployments: dict = {}


@router.post("/", response_model=Deployment)
async def create_deployment(
    config: ClusterConfiguration,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_current_session)
):
    """Create and start a new deployment"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    try:
        deployment_service = DeploymentService()
        deployment = deployment_service.create_deployment(config)
        
        # Store deployment
        _deployments[deployment.id] = deployment
        
        # Start deployment in background
        background_tasks.add_task(start_deployment_task, deployment.id)
        
        return deployment
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=List[Deployment])
async def list_deployments(session: Session = Depends(get_current_session)):
    """List all deployments"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    return list(_deployments.values())


@router.get("/{deployment_id}", response_model=Deployment)
async def get_deployment(
    deployment_id: str,
    session: Session = Depends(get_current_session)
):
    """Get a specific deployment"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    deployment = _deployments.get(deployment_id)
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")
    
    # Update status
    deployment_service = DeploymentService()
    deployment.status = deployment_service.get_deployment_status(deployment)
    
    return deployment


@router.delete("/{deployment_id}")
async def delete_deployment(
    deployment_id: str,
    background_tasks: BackgroundTasks,
    force: bool = False,
    session: Session = Depends(get_current_session)
):
    """Delete a deployment and clean up all resources"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    deployment = _deployments.get(deployment_id)
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")
    
    # Delete in background
    background_tasks.add_task(delete_deployment_task, deployment_id, force)
    
    return {
        "message": "Deployment cleanup started",
        "deployment_id": deployment_id,
        "cluster_name": deployment.cluster_name
    }


@router.get("/{deployment_id}/cleanup-preview")
async def get_cleanup_preview(
    deployment_id: str,
    session: Session = Depends(get_current_session)
):
    """Get preview of what will be cleaned up"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    deployment = _deployments.get(deployment_id)
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")
    
    from services.cleanup_service import CleanupService
    cleanup_service = CleanupService(aws_credentials=session.aws_credentials)
    preview = cleanup_service.get_cleanup_preview(deployment)
    
    return preview


@router.post("/{deployment_id}/cleanup")
async def cleanup_deployment(
    deployment_id: str,
    force: bool = False,
    session: Session = Depends(get_current_session)
):
    """Manually trigger cleanup for a deployment"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    deployment = _deployments.get(deployment_id)
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")
    
    from services.cleanup_service import CleanupService
    cleanup_service = CleanupService(aws_credentials=session.aws_credentials)
    result = cleanup_service.cleanup_deployment(deployment, force=force)
    
    # Update deployment status
    if result["status"] == "completed":
        deployment.status = DeploymentStatus.DELETED
        deployment.updated_at = datetime.utcnow()
    
    return result


async def start_deployment_task(deployment_id: str):
    """Background task to start deployment"""
    deployment = _deployments.get(deployment_id)
    if not deployment:
        return
    
    deployment_service = DeploymentService()
    deployment = deployment_service.start_deployment(deployment)
    deployment = deployment_service.deploy(deployment)
    _deployments[deployment_id] = deployment


async def delete_deployment_task(deployment_id: str, force: bool = False):
    """Background task to delete deployment"""
    deployment = _deployments.get(deployment_id)
    if not deployment:
        return
    
    from services.cleanup_service import CleanupService
    from datetime import datetime
    
    # Use cleanup service for proper resource cleanup
    cleanup_service = CleanupService()
    cleanup_result = cleanup_service.cleanup_deployment(deployment, force=force)
    
    # Update deployment status based on cleanup result
    if cleanup_result["status"] == "completed":
        deployment.status = DeploymentStatus.DELETED
    elif cleanup_result["status"] == "failed":
        deployment.status = DeploymentStatus.FAILED
        deployment.error_message = "; ".join(cleanup_result.get("errors", []))
    
    deployment.updated_at = datetime.utcnow()
    _deployments[deployment_id] = deployment

