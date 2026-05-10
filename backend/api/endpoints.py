"""
API Endpoints for BrainStormer OS
All REST API routes are defined here
"""

import os
import json
from typing import Optional, List
from datetime import datetime
from fastapi import APIRouter, Request, HTTPException, status, Depends, Body
from fastapi.responses import JSONResponse, HTMLResponse, FileResponse
from fastapi.security import HTTPBearer
from fastapi.staticfiles import StaticFiles

from backend.models import (
    ProjectCreate, ProjectResponse, ProjectDetail,
    TestRequest, RoadmapResponse, HealthResponse,
    ErrorResponse, TokenResponse
)
from backend.services.project_service import get_project_service
from backend.services.ollama_service import get_ollama_service
from backend.api.auth import verify_token, get_api_token, generate_new_token

# Create router
router = APIRouter(prefix="/api/v1", tags=["v1"])


# Health check endpoint
@router.get("/health", response_model=HealthResponse)
async def health_check(request: Request):
    """Check API health and dependencies"""
    try:
        # Check database
        db_connected = True
        try:
            from backend.database import get_db_manager
            db_manager = get_db_manager()
            session = db_manager.get_session()
            session.execute("SELECT 1")
            session.close()
        except Exception:
            db_connected = False
        
        # Check Ollama
        ollama = get_ollama_service()
        ollama_connected = await ollama.check_health()
        ollama_model = os.getenv("OLLAMA_MODEL", "mistral:7b")
        
        # Get active projects
        project_service = get_project_service()
        active_projects = len([p for p in project_service.get_projects() if p.status == "running"])
        
        return HealthResponse(
            status="ok",
            version="0.2.0-alpha",
            ollama_connected=ollama_connected,
            ollama_model=ollama_model if ollama_connected else None,
            database_connected=db_connected,
            active_projects=active_projects,
            queue_size=0
        )
    except Exception as e:
        return HealthResponse(
            status="error",
            version="0.2.0-alpha",
            ollama_connected=False,
            database_connected=False,
            active_projects=0,
            queue_size=0
        )


# Projects endpoints
@router.post("/projects", response_model=ProjectResponse)
async def create_project(
    project_data: ProjectCreate = Body(...),
    request: Request = None
):
    """Create a new optimization project"""
    try:
        # Verify token if present
        if request:
            try:
                verify_token(request)
            except HTTPException as e:
                if e.status_code != status.HTTP_401_UNAUTHORIZED:
                    raise e
                # Allow creation without token for local use
                pass
        
        project_service = get_project_service()
        project = project_service.create_project(project_data)
        
        return project
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/projects", response_model=List[ProjectResponse])
async def list_projects(
    limit: int = 100,
    offset: int = 0,
    request: Request = None
):
    """List all projects"""
    try:
        verify_token(request)
        
        project_service = get_project_service()
        projects = project_service.get_projects(limit=limit, offset=offset)
        
        return projects
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/projects/{project_id}", response_model=ProjectDetail)
async def get_project(
    project_id: str,
    request: Request = None
):
    """Get a project by ID with full details"""
    try:
        verify_token(request)
        
        project_service = get_project_service()
        project = project_service.get_project(project_id)
        
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {project_id} not found"
            )
        
        return project
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.put("/projects/{project_id}")
async def update_project(
    project_id: str,
    updates: dict = Body(...),
    request: Request = None
):
    """Update a project"""
    try:
        verify_token(request)
        
        project_service = get_project_service()
        project = project_service.update_project(project_id, updates)
        
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {project_id} not found"
            )
        
        return project
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.delete("/projects/{project_id}")
async def delete_project(
    project_id: str,
    request: Request = None
):
    """Delete a project and all its data"""
    try:
        verify_token(request)
        
        project_service = get_project_service()
        success = project_service.delete_project(project_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {project_id} not found"
            )
        
        return {"status": "deleted", "project_id": project_id}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# Project actions endpoints
@router.post("/projects/{project_id}/run")
async def run_project_tests(
    project_id: str,
    test_request: TestRequest = Body(default=None),
    request: Request = None
):
    """Run tests for a project"""
    try:
        verify_token(request)
        
        project_service = get_project_service()
        
        # Run tests
        result = await project_service.run_tests(
            project_id=project_id,
            max_tests=test_request.max_tests if test_request else None,
            test_mode=test_request.test_mode if test_request else "full"
        )
        
        if "error" in result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result["error"]
            )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/projects/{project_id}/stop")
async def stop_project_tests(
    project_id: str,
    request: Request = None
):
    """Stop running tests for a project"""
    try:
        verify_token(request)
        
        project_service = get_project_service()
        result = await project_service.stop_tests(project_id)
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/projects/{project_id}/resume")
async def resume_project_tests(
    project_id: str,
    request: Request = None
):
    """Resume paused tests for a project"""
    try:
        verify_token(request)
        
        project_service = get_project_service()
        result = await project_service.resume_tests(project_id)
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# Results endpoints
@router.get("/projects/{project_id}/results")
async def get_project_results(
    project_id: str,
    request: Request = None
):
    """Get test results for a project"""
    try:
        verify_token(request)
        
        project_service = get_project_service()
        results = project_service.get_results(project_id)
        
        if "error" in results:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=results["error"]
            )
        
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# Memory endpoints
@router.get("/projects/{project_id}/memory")
async def get_project_memory(
    project_id: str,
    filter_status: Optional[str] = None,
    filter_type: Optional[str] = None,
    search: Optional[str] = "",
    limit: int = 100,
    offset: int = 0,
    request: Request = None
):
    """Get memory entries for a project"""
    try:
        verify_token(request)
        
        project_service = get_project_service()
        
        # Convert filter strings to enums
        from backend.models import TestStatus as TS, IdeaType as IT
        
        status_filter = TS(filter_status) if filter_status else None
        type_filter = IT(filter_type) if filter_type else None
        
        memory = project_service.get_memory(
            project_id=project_id,
            filter_status=status_filter,
            filter_idea_type=type_filter,
            search=search,
            limit=limit,
            offset=offset
        )
        
        return {"memory": memory, "count": len(memory)}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# Roadmap endpoints
@router.post("/projects/{project_id}/roadmap")
async def generate_roadmap(
    project_id: str,
    num_steps: Optional[int] = 10,
    request: Request = None
):
    """Generate a test roadmap for a project"""
    try:
        verify_token(request)
        
        project_service = get_project_service()
        roadmap = await project_service.generate_roadmap(
            project_id=project_id,
            num_steps=num_steps
        )
        
        return roadmap
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/projects/{project_id}/roadmap/validate")
async def validate_roadmap(
    project_id: str,
    steps: List[dict] = Body(...),
    request: Request = None
):
    """Validate a generated roadmap"""
    try:
        verify_token(request)
        
        project_service = get_project_service()
        
        # Convert steps to RoadmapStep models
        from backend.models import RoadmapStep as RS, IdeaType as IT
        roadmap_steps = [
            RS(
                id=s.get("id", ""),
                label=s.get("label", ""),
                idea_type=IT(s.get("type", "axis")),
                parameters=s.get("parameters", {}),
                priority=s.get("priority", 0),
                dependencies=s.get("dependencies", []),
                status=s.get("status", "pending")
            )
            for s in steps
        ]
        
        validated = await project_service.validate_roadmap(
            project_id=project_id,
            steps=roadmap_steps
        )
        
        return validated
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# Ideas endpoints
@router.post("/projects/{project_id}/ideas")
async def generate_ideas(
    project_id: str,
    num_axes: Optional[int] = 5,
    num_wildcards: Optional[int] = 3,
    request: Request = None
):
    """Generate new ideas for a project"""
    try:
        verify_token(request)
        
        project_service = get_project_service()
        ideas = await project_service.generate_ideas(
            project_id=project_id,
            num_axes=num_axes,
            num_wildcards=num_wildcards
        )
        
        return ideas
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# Export endpoints
@router.get("/projects/{project_id}/export")
async def export_project(
    project_id: str,
    format: str = "markdown",
    request: Request = None
):
    """Export project results in specified format"""
    try:
        verify_token(request)
        
        project_service = get_project_service()
        
        if format == "markdown":
            content = project_service.export_to_markdown(project_id)
            return JSONResponse(content={"format": "markdown", "content": content})
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported format: {format}. Use 'markdown' or 'json'"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# Token endpoints
@router.get("/token", response_model=TokenResponse)
async def get_token(request: Request = None):
    """Get the current API token"""
    try:
        # This endpoint doesn't require authentication
        token = get_api_token()
        return TokenResponse(token=token)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/token/regenerate", response_model=TokenResponse)
async def regenerate_token(request: Request = None):
    """Generate a new API token"""
    try:
        verify_token(request)
        
        token = generate_new_token()
        return TokenResponse(token=token)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# Ollama endpoints
@router.get("/ollama/health")
async def ollama_health(request: Request = None):
    """Check Ollama health"""
    try:
        verify_token(request)
        
        ollama = get_ollama_service()
        connected = await ollama.check_health()
        models = await ollama.list_models()
        
        return {
            "connected": connected,
            "models": models,
            "current_model": os.getenv("OLLAMA_MODEL", "mistral:7b")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# System endpoints
@router.get("/system/info")
async def system_info(request: Request = None):
    """Get system information"""
    try:
        verify_token(request)
        
        return {
            "version": "0.2.0-alpha",
            "license": "AGPL-3.0",
            "platform": "macOS",
            "python_version": f"{os.sys.version_info.major}.{os.sys.version_info.minor}",
            "api_version": "1.0"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# Error handlers
@router.get("/projects/{project_id}/tests")
async def get_project_tests(
    project_id: str,
    request: Request = None
):
    """Alias for /results endpoint"""
    return await get_project_results(project_id, request)


# Device connection endpoints
@router.post("/projects/{project_id}/test-connection")
async def test_device_connection(
    project_id: str,
    request: Request = None
):
    """Test SSH connection to the device configured in a project"""
    try:
        from backend.services.project_service import get_project_service
        from backend.services.device_manager import get_device_manager
        
        # Verify token
        await verify_token(request)
        
        project_service = get_project_service()
        device_manager = get_device_manager()
        
        # Get project
        project = project_service.get_project(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {project_id} not found"
            )
        
        # Test connection
        result = await device_manager.test_connection(project)
        
        if result.success:
            return {
                "success": True,
                "message": "Connection successful",
                "output": result.stdout
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Connection failed: {result.error_message}"
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Connection test failed: {str(e)}"
        )


@router.post("/projects/{project_id}/execute-setup")
async def execute_setup_commands(
    project_id: str,
    request: Request = None
):
    """Execute setup commands on the configured device"""
    try:
        from backend.services.project_service import get_project_service
        from backend.services.device_manager import get_device_manager
        
        # Verify token
        await verify_token(request)
        
        project_service = get_project_service()
        device_manager = get_device_manager()
        
        # Get project
        project = project_service.get_project(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {project_id} not found"
            )
        
        # Execute setup commands
        results = await device_manager.execute_setup_commands(project)
        
        return {
            "success": all(r.success for r in results),
            "results": [
                {
                    "success": r.success,
                    "stdout": r.stdout,
                    "stderr": r.stderr,
                    "error": r.error_message
                }
                for r in results
            ]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Setup execution failed: {str(e)}"
        )


@router.post("/projects/{project_id}/execute-measure")
async def execute_measure_commands(
    project_id: str,
    request: Request = None
):
    """Execute measurement commands on the configured device"""
    try:
        from backend.services.project_service import get_project_service
        from backend.services.device_manager import get_device_manager
        
        # Verify token
        await verify_token(request)
        
        project_service = get_project_service()
        device_manager = get_device_manager()
        
        # Get project
        project = project_service.get_project(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {project_id} not found"
            )
        
        # Execute measure commands
        results = await device_manager.execute_measure_commands(project)
        
        # Parse metrics from output
        metrics = {}
        for r in results:
            if r.success and r.stdout:
                # Try to parse key: value patterns
                for line in r.stdout.split('\n'):
                    if ':' in line:
                        key, value = line.split(':', 1)
                        metrics[key.strip()] = value.strip()
        
        return {
            "success": all(r.success for r in results),
            "results": [
                {
                    "success": r.success,
                    "stdout": r.stdout,
                    "stderr": r.stderr,
                    "error": r.error_message
                }
                for r in results
            ],
            "parsed_metrics": metrics
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Measurement execution failed: {str(e)}"
        )


@router.post("/projects/{project_id}/execute-cleanup")
async def execute_cleanup_commands(
    project_id: str,
    request: Request = None
):
    """Execute cleanup commands on the configured device"""
    try:
        from backend.services.project_service import get_project_service
        from backend.services.device_manager import get_device_manager
        
        # Verify token
        await verify_token(request)
        
        project_service = get_project_service()
        device_manager = get_device_manager()
        
        # Get project
        project = project_service.get_project(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project {project_id} not found"
            )
        
        # Execute cleanup commands
        results = await device_manager.execute_cleanup_commands(project)
        
        return {
            "success": all(r.success for r in results),
            "results": [
                {
                    "success": r.success,
                    "stdout": r.stdout,
                    "stderr": r.stderr,
                    "error": r.error_message
                }
                for r in results
            ]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Cleanup execution failed: {str(e)}"
        )
