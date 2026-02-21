"""
Brain Content API
Manage protocols, skills, standards, and workflows.
"""

from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel
from typing import Optional
from kernel.core.brain_manager import get_brain_manager

router = APIRouter(prefix="/api/brain", tags=["brain"])

class FileContent(BaseModel):
    content: str

@router.get("/{category}/files")
async def list_brain_files(category: str):
    """List all files in a brain category."""
    valid_categories = ["protocols", "skills", "standards", "workflows"]
    if category not in valid_categories:
        raise HTTPException(status_code=400, detail=f"Invalid category. Must be one of: {valid_categories}")
    
    mgr = get_brain_manager()
    files = mgr.list_files(category)
    return {"category": category, "files": files}

@router.get("/{category}/{filename}")
async def read_brain_file(category: str, filename: str):
    """Read content of a specific brain file."""
    mgr = get_brain_manager()
    content = mgr.read_file(category, filename)
    
    if content is None:
        raise HTTPException(status_code=404, detail=f"File not found: {filename}")
    
    return {"category": category, "filename": filename, "content": content}

@router.post("/{category}/{filename}")
async def write_brain_file(category: str, filename: str, data: FileContent):
    """Write content to a brain file."""
    if not filename.endswith('.md'):
        raise HTTPException(status_code=400, detail="Filename must end with .md")
    
    mgr = get_brain_manager()
    try:
        mgr.write_file(category, filename, data.content)
        return {"status": "success", "category": category, "filename": filename}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/{category}/{filename}")
async def delete_brain_file(category: str, filename: str):
    """Delete a brain file."""
    mgr = get_brain_manager()
    try:
        mgr.delete_file(category, filename)
        return {"status": "success", "category": category, "filename": filename}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
