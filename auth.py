import os
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Security scheme
security = HTTPBearer()

def get_auth_token() -> str:
    """Get the authentication token from environment variables"""
    token = os.getenv("AUTH_TOKEN")
    if not token:
        raise RuntimeError("AUTH_TOKEN not found in environment variables")
    return token

async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> bool:
    """
    Verify the provided token against the one stored in environment variables
    
    Args:
        credentials: HTTPAuthorizationCredentials from the request header
        
    Returns:
        bool: True if token is valid
        
    Raises:
        HTTPException: 401 if token is invalid or missing
    """
    expected_token = get_auth_token()
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if credentials.credentials != expected_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return True 