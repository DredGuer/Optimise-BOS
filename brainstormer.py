#!/usr/bin/env python3
"""
BrainStormer OS - Main Entry Point
Système d'optimisation autonome et logique pour résoudre n'importe quelle problématique

Usage:
    python brainstormer.py [command] [options]

Commands:
    start       Start the web server
    test        Run tests for a project
    generate    Generate ideas or roadmap
    export      Export project data
    token       Manage API token
    health      Check system health
    version     Show version information
"""

import os
import sys
import argparse
import asyncio
from pathlib import Path

# Add the project directory to the path
PROJECT_DIR = Path(__file__).parent
sys.path.insert(0, str(PROJECT_DIR))


def main():
    parser = argparse.ArgumentParser(
        description="BrainStormer OS - Système d'optimisation autonome",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python brainstormer.py start                    # Start the web server
  python brainstormer.py start --port 8080       # Start on custom port
  python brainstormer.py test <project_id>        # Run tests for a project
  python brainstormer.py token                   # Show API token
  python brainstormer.py token --new             # Generate new token
  python brainstormer.py health                  # Check system health
  python brainstormer.py version                 # Show version
        """
    )
    
    parser.add_argument(
        "command",
        nargs="?",
        default="start",
        choices=["start", "test", "generate", "export", "token", "health", "version"],
        help="Command to execute (default: start)"
    )
    
    # Global options
    parser.add_argument(
        "--port", "-p",
        type=int,
        default=None,
        help="Port for the web server (default: 8000 or from .env)"
    )
    parser.add_argument(
        "--host", "-H",
        type=str,
        default=None,
        help="Host for the web server (default: 0.0.0.0)"
    )
    parser.add_argument(
        "--debug", "-d",
        action="store_true",
        help="Enable debug mode"
    )
    
    # Command-specific arguments
    parser.add_argument(
        "project_id",
        nargs="?",
        help="Project ID for test, generate, and export commands"
    )
    parser.add_argument(
        "--new",
        action="store_true",
        help="Generate new token (for token command)"
    )
    parser.add_argument(
        "--format", "-f",
        choices=["markdown", "json"],
        default="markdown",
        help="Export format (for export command)"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Output file path (for export command)"
    )
    
    args = parser.parse_args()
    
    # Set environment variables from command line
    if args.port:
        os.environ["BRAINSTORMER_PORT"] = str(args.port)
    if args.host:
        os.environ["BRAINSTORMER_HOST"] = args.host
    
    # Execute command
    if args.command == "start":
        cmd_start(args)
    elif args.command == "test":
        cmd_test(args)
    elif args.command == "generate":
        cmd_generate(args)
    elif args.command == "export":
        cmd_export(args)
    elif args.command == "token":
        cmd_token(args)
    elif args.command == "health":
        cmd_health(args)
    elif args.command == "version":
        cmd_version(args)
    else:
        parser.print_help()


def cmd_start(args):
    """Start the web server"""
    from backend.main import app
    import uvicorn
    
    port = int(os.getenv("BRAINSTORMER_PORT", "8000"))
    host = os.getenv("BRAINSTORMER_HOST", "0.0.0.0")
    
    print("=" * 60)
    print("BrainStormer OS v0.2.0-alpha")
    print("=" * 60)
    print(f"API: http://{host}:{port}/api/v1")
    print(f"UI:  http://{host}:{port}/ui")
    print(f"Docs: http://{host}:{port}/api/v1/docs")
    print("=" * 60)
    
    # Initialize components
    try:
        from backend.database import get_db_manager
        db_manager = get_db_manager()
        print(f"✓ Database: {db_manager.database_url}")
    except Exception as e:
        print(f"✗ Database error: {e}")
    
    try:
        from backend.api.auth import get_api_token
        token = get_api_token()
        print(f"✓ API Token: {token[:16]}...")
    except Exception as e:
        print(f"✗ Token error: {e}")
    
    try:
        import asyncio
        from backend.services.ollama_service import get_ollama_service
        
        async def check_ollama():
            ollama = get_ollama_service()
            connected = await ollama.check_health()
            if connected:
                models = await ollama.list_models()
                print(f"✓ Ollama: connected ({len(models)} models)")
            else:
                print("⚠ Ollama: not available (LLM features limited)")
        
        asyncio.run(check_ollama())
    except Exception as e:
        print(f"✗ Ollama check error: {e}")
    
    print("=" * 60)
    print("Press Ctrl+C to stop the server")
    print("=" * 60)
    
    uvicorn.run(
        "backend.main:app",
        host=host,
        port=port,
        reload=args.debug,
        log_level="debug" if args.debug else "info"
    )


async def cmd_test(args):
    """Run tests for a project"""
    if not args.project_id:
        print("Error: Project ID required")
        print("Usage: python brainstormer.py test <project_id>")
        sys.exit(1)
    
    from backend.services.project_service import get_project_service
    
    project_service = get_project_service()
    
    print(f"Running tests for project: {args.project_id}")
    
    try:
        result = await project_service.run_tests(
            project_id=args.project_id,
            test_mode="full"
        )
        
        if "error" in result:
            print(f"Error: {result['error']}")
            sys.exit(1)
        
        print(f"\nTest Results:")
        print(f"  Status: {result['status']}")
        print(f"  Total: {result['statistics']['total']}")
        print(f"  Successful: {result['statistics']['successful']}")
        print(f"  Failed: {result['statistics']['failed']}")
        print(f"  Rejected: {result['statistics']['rejected']}")
        
        if result.get("best_solution"):
            best = result["best_solution"]
            print(f"\n🏆 Best Solution:")
            print(f"  Idea: {best['idea']}")
            print(f"  Score: {best['score']:.2f}")
            
            if best.get("metrics"):
                print(f"  Metrics:")
                for key, value in best["metrics"].items():
                    if value is not None:
                        print(f"    {key}: {value}")
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


async def cmd_generate(args):
    """Generate ideas or roadmap"""
    if not args.project_id:
        print("Error: Project ID required")
        print("Usage: python brainstormer.py generate <project_id>")
        sys.exit(1)
    
    from backend.services.project_service import get_project_service
    
    project_service = get_project_service()
    
    print(f"Generating for project: {args.project_id}")
    
    try:
        # Generate roadmap
        roadmap = await project_service.generate_roadmap(
            project_id=args.project_id,
            num_steps=10
        )
        
        print(f"\nGenerated Roadmap ({len(roadmap.steps)} steps):")
        for i, step in enumerate(roadmap.steps, 1):
            print(f"  {i}. {step.label} (priority: {step.priority})")
            if step.parameters:
                print(f"     Parameters: {step.parameters}")
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


async def cmd_export(args):
    """Export project data"""
    if not args.project_id:
        print("Error: Project ID required")
        print("Usage: python brainstormer.py export <project_id> [--format markdown|json] [--output file]")
        sys.exit(1)
    
    from backend.services.project_service import get_project_service
    
    project_service = get_project_service()
    
    print(f"Exporting project: {args.project_id}")
    
    try:
        content = project_service.export_to_markdown(args.project_id)
        
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"Exported to: {args.output}")
        else:
            print(f"\n{content}")
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


def cmd_token(args):
    """Manage API token"""
    from backend.api.auth import get_api_token, generate_new_token
    
    if args.new:
        token = generate_new_token()
        print(f"New API Token: {token}")
    else:
        token = get_api_token()
        print(f"Current API Token: {token}")


def cmd_health(args):
    """Check system health"""
    import asyncio
    from backend.api.endpoints import health_check
    
    async def check():
        class MockRequest:
            pass
        
        result = await health_check(MockRequest())
        
        print("System Health:")
        print(f"  Status: {result.status}")
        print(f"  Version: {result.version}")
        print(f"  Ollama: {'✓ Connected' if result.ollama_connected else '✗ Not connected'}")
        if result.ollama_model:
            print(f"  Ollama Model: {result.ollama_model}")
        print(f"  Database: {'✓ Connected' if result.database_connected else '✗ Not connected'}")
        print(f"  Active Projects: {result.active_projects}")
    
    asyncio.run(check())


def cmd_version(args):
    """Show version information"""
    print("BrainStormer OS v0.2.0-alpha")
    print("License: AGPL-3.0")
    print("Platform: macOS (Ventura / Sonoma)")
    print("Author: Adrien NAULT")
    print("")
    print("Components:")
    print("  - Backend: FastAPI")
    print("  - Database: SQLite")
    print("  - LLM: Ollama (Mistral 7B)")
    print("  - UI: HTML/CSS/JS (Vanilla)")


if __name__ == "__main__":
    main()
