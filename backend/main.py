"""
BrainStormer OS - Main Application
FastAPI server for the optimization system
"""

import os
import sys
from pathlib import Path
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, FileResponse

from backend.api.endpoints import router as api_router
from backend.api.auth import get_api_token
from backend.database import get_db_manager
from backend.services.project_service import get_project_service

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


def create_app():
    """Create and configure the FastAPI application"""
    
    app = FastAPI(
        title="BrainStormer OS API",
        description="Système d'optimisation autonome et logique pour résoudre n'importe quelle problématique",
        version="0.2.0-alpha",
        license_info={
            "name": "AGPL-3.0",
            "url": "https://www.gnu.org/licenses/agpl-3.0.html"
        },
        openapi_url="/api/v1/openapi.json",
        docs_url="/api/v1/docs",
        redoc_url="/api/v1/redoc"
    )
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # For local development
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include API routes
    app.include_router(api_router)
    
    # Setup static files
    app.mount("/static", StaticFiles(directory="frontend/static"), name="static")
    
    # Setup templates
    templates = Jinja2Templates(directory="frontend/templates")
    
    # WebSocket for real-time updates
    @app.websocket("/ws/{project_id}")
    async def websocket_endpoint(websocket: WebSocket, project_id: str):
        """WebSocket endpoint for real-time project updates"""
        await websocket.accept()
        
        try:
            project_service = get_project_service()
            
            # Send initial state
            project = project_service.get_project(project_id)
            if project:
                await websocket.send_json({
                    "type": "project_state",
                    "project": {
                        "id": project.id,
                        "title": project.title,
                        "status": project.status.value,
                        "progress": project.progress
                    }
                })
            
            # Keep connection alive and send updates
            while True:
                data = await websocket.receive_text()
                
                if data == "ping":
                    await websocket.send_text("pong")
                elif data == "subscribe":
                    # Subscribe to project updates
                    await websocket.send_json({
                        "type": "subscribed",
                        "project_id": project_id
                    })
        
        except WebSocketDisconnect:
            print(f"WebSocket disconnected for project {project_id}")
    
    # Serve the UI
    @app.get("/", response_class=HTMLResponse)
    async def read_root(request: Request):
        """Serve the main UI"""
        try:
            # Try to serve the mockup HTML
            mockup_path = Path(__file__).parent.parent / "brainstormer_os_ui_mockup.html"
            if mockup_path.exists():
                return FileResponse(mockup_path)
        except Exception:
            pass
        
        # Fallback: simple HTML
        return HTMLResponse("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>BrainStormer OS</title>
            <meta http-equiv="refresh" content="0; url=/ui">
        </head>
        <body>
            <p>Redirecting to <a href="/ui">BrainStormer OS UI</a>...</p>
        </body>
        </html>
        """)
    
    @app.get("/ui", response_class=HTMLResponse)
    async def ui(request: Request):
        """Serve the main UI"""
        try:
            mockup_path = Path(__file__).parent.parent / "brainstormer_os_ui_mockup.html"
            if mockup_path.exists():
                return FileResponse(mockup_path)
        except Exception:
            pass
        
        return HTMLResponse("UI not found")
    
    @app.get("/api/token")
    async def get_token():
        """Get API token (for UI to use)"""
        return {"token": get_api_token()}
    
    @app.get("/health")
    async def health():
        """Simple health check"""
        return {"status": "ok", "version": "0.2.0-alpha"}
    
    return app


# Create the app
app = create_app()


if __name__ == "__main__":
    import uvicorn
    
    # Get configuration
    port = int(os.getenv("BRAINSTORMER_PORT", "8000"))
    host = os.getenv("BRAINSTORMER_HOST", "0.0.0.0")
    
    print(f"Starting BrainStormer OS v0.2.0-alpha...")
    print(f"API will be available at http://{host}:{port}")
    print(f"UI will be available at http://{host}:{port}/ui")
    
    # Initialize database
    try:
        db_manager = get_db_manager()
        print(f"Database connected: {db_manager.database_url}")
    except Exception as e:
        print(f"Database connection error: {e}")
    
    # Check Ollama
    try:
        import asyncio
        from backend.services.ollama_service import get_ollama_service
        
        async def check_ollama():
            ollama = get_ollama_service()
            connected = await ollama.check_health()
            if connected:
                models = await ollama.list_models()
                print(f"Ollama connected with models: {models}")
            else:
                print("Ollama not available - some features will be limited")
        
        asyncio.run(check_ollama())
    except Exception as e:
        print(f"Ollama check error: {e}")
    
    # Start server
    uvicorn.run(
        "backend.main:app",
        host=host,
        port=port,
        reload=False,
        log_level="info"
    )
