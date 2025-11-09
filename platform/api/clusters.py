"""
Cluster Management API endpoints
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Any
from api.auth import get_current_session
from auth.session_manager import Session
from api.deployments import _deployments
from models.deployment import Deployment

router = APIRouter(prefix="/api/clusters", tags=["clusters"])


@router.get("/")
async def list_clusters(session: Session = Depends(get_current_session)):
    """List all clusters"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    clusters = []
    for deployment in _deployments.values():
        clusters.append({
            "id": deployment.id,
            "name": deployment.cluster_name,
            "blueprint_id": deployment.blueprint_id,
            "status": deployment.status.value,
            "created_at": deployment.created_at.isoformat(),
            "updated_at": deployment.updated_at.isoformat()
        })
    
    return {"clusters": clusters}


@router.get("/{cluster_id}")
async def get_cluster(cluster_id: str, session: Session = Depends(get_current_session)):
    """Get cluster details"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    deployment = _deployments.get(cluster_id)
    if not deployment:
        raise HTTPException(status_code=404, detail="Cluster not found")
    
    return {
        "id": deployment.id,
        "name": deployment.cluster_name,
        "blueprint_id": deployment.blueprint_id,
        "status": deployment.status.value,
        "configuration": deployment.configuration,
        "outputs": deployment.outputs,
        "created_at": deployment.created_at.isoformat(),
        "updated_at": deployment.updated_at.isoformat()
    }


@router.get("/{cluster_id}/cleanup-preview")
async def get_cluster_cleanup_preview(
    cluster_id: str,
    session: Session = Depends(get_current_session)
):
    """Get cleanup preview for a cluster"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    from api.deployments import _deployments
    deployment = _deployments.get(cluster_id)
    if not deployment:
        raise HTTPException(status_code=404, detail="Cluster not found")
    
    from services.cleanup_service import CleanupService
    cleanup_service = CleanupService(aws_credentials=session.aws_credentials)
    preview = cleanup_service.get_cleanup_preview(deployment)
    
    return preview

