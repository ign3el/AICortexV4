"""
Model Providers API
Manage model providers and configurations in models.json.
"""

from fastapi import APIRouter, HTTPException, Body
from typing import Dict, Any, List
import json
from pathlib import Path

router = APIRouter(prefix="/api/model-providers", tags=["model-providers"])

def get_models_file_path() -> Path:
    """Get path to models.json file."""
    return Path(__file__).parent.parent.parent / "registry" / "models.json"

def load_models_config() -> Dict[str, Any]:
    """Load models.json configuration."""
    models_path = get_models_file_path()
    if not models_path.exists():
        return {"categories": {}}
    
    with open(models_path, 'r') as f:
        return json.load(f)

def save_models_config(config: Dict[str, Any]):
    """Save models.json configuration."""
    models_path = get_models_file_path()
    models_path.parent.mkdir(parents=True, exist_ok=True)
    with open(models_path, 'w') as f:
        json.dump(config, f, indent=2)

@router.get("/config")
async def get_model_providers_config():
    """Get entire models.json configuration."""
    try:
        config = load_models_config()
        return {"config": config}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/config")
async def update_model_providers_config(config: Dict[str, Any] = Body(...)):
    """Update entire models.json configuration."""
    try:
        save_models_config(config)
        return {"status": "success", "message": "Model providers configuration updated"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/categories")
async def get_categories():
    """Get all model categories."""
    config = load_models_config()
    return {"categories": list(config.get("categories", {}).keys())}

@router.post("/categories/{category}")
async def update_category(category: str, models: Dict[str, Any] = Body(...)):
    """Update a specific model category."""
    try:
        config = load_models_config()
        if "categories" not in config:
            config["categories"] = {}
        
        config["categories"][category] = models
        save_models_config(config)
        return {"status": "success", "category": category}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/categories/{category}")
async def delete_category(category: str):
    """Delete a model category."""
    try:
        config = load_models_config()
        if "categories" in config and category in config["categories"]:
            del config["categories"][category]
            save_models_config(config)
            return {"status": "success", "category": category}
        else:
            raise HTTPException(status_code=404, detail=f"Category '{category}' not found")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
