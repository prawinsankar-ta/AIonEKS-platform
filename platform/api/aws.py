"""
AWS Service API endpoints
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from api.auth import get_current_session
from auth.session_manager import Session
from services.aws_service import AWSService

router = APIRouter(prefix="/api/aws", tags=["aws"])


@router.get("/regions")
async def get_regions(session: Session = Depends(get_current_session)):
    """Get available AWS regions"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    aws_service = AWSService(credentials=session.aws_credentials)
    return {"regions": aws_service.get_available_regions()}


@router.get("/availability-zones")
async def get_availability_zones(
    region: Optional[str] = None,
    session: Session = Depends(get_current_session)
):
    """Get availability zones for a region"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    aws_service = AWSService(credentials=session.aws_credentials, region=region)
    return {"availability_zones": aws_service.get_availability_zones(region)}


@router.get("/instance-types")
async def get_instance_types(
    instance_family: Optional[str] = None,
    session: Session = Depends(get_current_session)
):
    """Get available EC2 instance types"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    aws_service = AWSService(credentials=session.aws_credentials)
    return {"instance_types": aws_service.get_instance_types(instance_family)}


@router.get("/eks-versions")
async def get_eks_versions(session: Session = Depends(get_current_session)):
    """Get available EKS cluster versions"""
    if not session:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    aws_service = AWSService(credentials=session.aws_credentials)
    return {"versions": aws_service.get_eks_cluster_versions()}

