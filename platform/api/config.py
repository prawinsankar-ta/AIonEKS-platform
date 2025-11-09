"""
Configuration API endpoints
"""
from fastapi import APIRouter, HTTPException
from typing import Dict, Any, Optional
from pydantic import BaseModel
from models.cluster_config import ClusterConfiguration, UserMode
from models.blueprint import ParameterDefinition
from services.config_service import ConfigurationBuilder
from services.terraform_service import TerraformConfigGenerator
from services.blueprint_service import get_blueprint_registry

router = APIRouter(prefix="/api/config", tags=["configuration"])


class ConfigurationRequest(BaseModel):
    """Request model for configuration creation"""
    blueprint_id: str
    user_input: Dict[str, Any]
    user_mode: UserMode = UserMode.BEGINNER


class ConfigurationResponse(BaseModel):
    """Response model for configuration"""
    configuration: Dict[str, Any]
    validation: Dict[str, Any]
    terraform_preview: str


@router.post("/build", response_model=ConfigurationResponse)
async def build_configuration(request: ConfigurationRequest):
    """Build a cluster configuration from user input"""
    try:
        builder = ConfigurationBuilder()
        config = builder.build_configuration(
            blueprint_id=request.blueprint_id,
            user_input=request.user_input,
            user_mode=request.user_mode
        )
        
        # Get validation result
        registry = get_blueprint_registry()
        blueprint = registry.get_blueprint(request.blueprint_id)
        from services.config_service import ConfigurationValidator
        validator = ConfigurationValidator()
        validation = validator.validate_configuration(config, blueprint)
        
        # Get terraform preview
        terraform_gen = TerraformConfigGenerator()
        terraform_preview = terraform_gen.get_terraform_preview(config)
        
        return ConfigurationResponse(
            configuration=config.dict(),
            validation={
                "valid": validation.valid,
                "errors": validation.errors,
                "warnings": validation.warnings,
                "missing_required": validation.missing_required
            },
            terraform_preview=terraform_preview
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/{blueprint_id}/parameters")
async def get_parameters(
    blueprint_id: str,
    user_mode: UserMode = UserMode.BEGINNER
):
    """Get required and optional parameters for a blueprint"""
    builder = ConfigurationBuilder()
    
    try:
        required = builder.get_required_parameters(blueprint_id, user_mode)
        optional = builder.get_optional_parameters(blueprint_id, user_mode)
        
        return {
            "required": [p.dict() for p in required],
            "optional": [p.dict() for p in optional]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/validate")
async def validate_configuration(request: ConfigurationRequest):
    """Validate a configuration without building it"""
    try:
        builder = ConfigurationBuilder()
        config = builder.build_configuration(
            blueprint_id=request.blueprint_id,
            user_input=request.user_input,
            user_mode=request.user_mode
        )
        
        registry = get_blueprint_registry()
        blueprint = registry.get_blueprint(request.blueprint_id)
        
        from services.config_service import ConfigurationValidator
        validator = ConfigurationValidator()
        validation = validator.validate_configuration(config, blueprint)
        
        return {
            "valid": validation.valid,
            "errors": validation.errors,
            "warnings": validation.warnings,
            "missing_required": validation.missing_required
        }
    except ValueError as e:
        return {
            "valid": False,
            "errors": [str(e)],
            "warnings": [],
            "missing_required": []
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

