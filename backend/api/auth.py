"""
Authentication middleware for BrainStormer OS API
"""

import os
import secrets
from typing import Optional
from fastapi import Request, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# Generate or load API token
TOKEN_FILE = ".env"
API_TOKEN = None


def get_api_token() -> str:
    """Get or generate the API token"""
    global API_TOKEN
    
    if API_TOKEN:
        return API_TOKEN
    
    # Try to load from .env file
    try:
        import dotenv
        dotenv.load_dotenv(TOKEN_FILE)
        token = os.getenv("BRAINSTORMER_API_TOKEN")
        
        if token:
            API_TOKEN = token
            return token
    except Exception:
        pass
    
    # Generate new token
    API_TOKEN = secrets.token_urlsafe(64)
    
    # Save to .env file
    try:
        with open(TOKEN_FILE, "a") as f:
            f.write(f"\nBRAINSTORMER_API_TOKEN={API_TOKEN}\n")
    except Exception:
        pass
    
    return API_TOKEN


def generate_new_token() -> str:
    """Generate a new API token"""
    global API_TOKEN
    API_TOKEN = secrets.token_urlsafe(64)
    
    # Update .env file
    try:
        # Read existing .env
        env_lines = []
        try:
            with open(TOKEN_FILE, "r") as f:
                env_lines = f.readlines()
        except Exception:
            pass
        
        # Update or add token
        updated = False
        for i, line in enumerate(env_lines):
            if line.startswith("BRAINSTORMER_API_TOKEN="):
                env_lines[i] = f"BRAINSTORMER_API_TOKEN={API_TOKEN}\n"
                updated = True
                break
        
        if not updated:
            env_lines.append(f"BRAINSTORMER_API_TOKEN={API_TOKEN}\n")
        
        with open(TOKEN_FILE, "w") as f:
            f.writelines(env_lines)
    except Exception:
        pass
    
    return API_TOKEN


class APIAuthBearer(HTTPBearer):
    """Bearer token authentication"""
    
    def __init__(self, auto_error: bool = True):
        super().__init__(auto_error=auto_error)
    
    async def __call__(self, request: Request):
        """Validate the API token"""
        await super().__call__(request)
        
        credentials: HTTPAuthorizationCredentials = await super().__call__(request)
        
        if not credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing authentication token",
                headers={"WWW-Authenticate": "Bearer"}
            )
        
        token = credentials.credentials
        expected_token = get_api_token()
        
        if token != expected_token:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid authentication token"
            )
        
        return token


# Security scheme
api_auth = APIAuthBearer()


def verify_token(request: Request) -> str:
    """Verify the API token from request"""
    auth_header = request.headers.get("Authorization")
    
    if not auth_header:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization header",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    # Extract token from Bearer scheme
    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format. Use: Bearer <token>",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    token = auth_header[7:]  # Remove "Bearer " prefix
    expected_token = get_api_token()
    
    if token != expected_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API token"
        )
    
    return token
