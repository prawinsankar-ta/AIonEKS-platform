"""
Blueprint API endpoints
"""
from fastapi import APIRouter, HTTPException
from typing import List, Optional
from models.blueprint import BlueprintDefinition, BlueprintType
from services.blueprint_service import get_blueprint_registry

router = APIRouter(prefix="/api/blueprints", tags=["blueprints"])


@router.get("/", response_model=List[BlueprintDefinition])
async def list_blueprints(
    blueprint_type: Optional[BlueprintType] = None,
    beginner_friendly: Optional[bool] = None
):
    """List all available blueprints"""
    registry = get_blueprint_registry()
    return registry.list_blueprints(blueprint_type=blueprint_type, beginner_friendly=beginner_friendly)


@router.get("/{blueprint_id}", response_model=BlueprintDefinition)
async def get_blueprint(blueprint_id: str):
    """Get a specific blueprint by ID"""
    registry = get_blueprint_registry()
    blueprint = registry.get_blueprint(blueprint_id)
    
    if not blueprint:
        raise HTTPException(status_code=404, detail=f"Blueprint {blueprint_id} not found")
    
    return blueprint


@router.get("/templates/one-click", response_model=List[BlueprintDefinition])
async def get_one_click_templates():
    """Get all one-click templates"""
    registry = get_blueprint_registry()
    return registry.get_one_click_templates()

