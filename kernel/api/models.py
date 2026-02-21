"""
Models API
Expose available models from registry.
"""

from fastapi import APIRouter
from pathlib import Path
import json

router = APIRouter(prefix="/api/models", tags=["models"])

@router.get("")
async def get_available_models():
    """Get all available models from registry."""
    models_file = Path(__file__).parent.parent.parent / "registry" / "models.json"
    
    if not models_file.exists():
        return {"openrouter": [], "categories": {}}
    
    with open(models_file, 'r') as f:
        config = json.load(f)
    
    # Extract unique OpenRouter models
    openrouter_models = set()
    categories = {}
    
    for category_name, category_config in config.items():
        categories[category_name] = {
            "tier1": category_config.get("tier1_primary", {}),
            "tier2": category_config.get("tier2_fallback", {}),
            "tier3": category_config.get("tier3_safety", {})
        }
        
        for tier in ["tier1_primary", "tier2_fallback", "tier3_safety"]:
            tier_config = category_config.get(tier, {})
            if tier_config.get("provider") == "openrouter":
                model_id = tier_config.get("model")
                if model_id:
                    openrouter_models.add(model_id)
    
    # Format for dropdown
    models_list = [
        {"id": model, "name": model.replace(":", " - ").replace("/", " / ")}
        for model in sorted(openrouter_models)
    ]
    
    return {
        "openrouter": models_list,
        "categories": categories
    }
