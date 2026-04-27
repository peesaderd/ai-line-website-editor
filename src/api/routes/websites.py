"""Website management routes"""

import json
from typing import List
from uuid import UUID
from fastapi import APIRouter, HTTPException, BackgroundTasks
from cryptography.fernet import Fernet

from src.api.schemas import (
    WebsiteCreate, WebsiteUpdate, WebsiteResponse, WebsiteTestResponse
)
from src.connectors import get_connector
from src.config import get_settings

router = APIRouter(prefix="/websites", tags=["Websites"])


def get_encryption_key():
    """Get encryption key for credentials"""
    settings = get_settings()
    # Use first 32 bytes for Fernet
    key = settings.ENCRYPTION_KEY.encode()[:32]
    return key


def encrypt_credentials(credentials: dict) -> str:
    """Encrypt credentials for storage"""
    key = get_encryption_key()
    fernet = Fernet(key)
    data = json.dumps(credentials).encode()
    return fernet.encrypt(data).decode()


def decrypt_credentials(encrypted: str) -> dict:
    """Decrypt credentials"""
    key = get_encryption_key()
    fernet = Fernet(key)
    data = fernet.decrypt(encrypted.encode())
    return json.loads(data.decode())


@router.post("", response_model=WebsiteResponse)
async def create_website(website_data: WebsiteCreate):
    """Add new website connection"""
    # TODO: Implement with actual database
    
    # Encrypt credentials
    encrypted = encrypt_credentials(website_data.credentials)
    
    return {
        "id": "temp-uuid",
        "name": website_data.name,
        "website_type": website_data.website_type,
        "settings": website_data.settings or {},
        "default_workflow": website_data.default_workflow,
        "is_active": True,
        "created_at": "2024-01-01T00:00:00Z"
    }


@router.get("", response_model=List[WebsiteResponse])
async def list_websites(organization_id: UUID = None):
    """List all websites"""
    # TODO: Implement with actual database
    return []


@router.get("/{website_id}", response_model=WebsiteResponse)
async def get_website(website_id: UUID):
    """Get website by ID"""
    # TODO: Implement with actual database
    raise HTTPException(status_code=404, detail="Website not found")


@router.put("/{website_id}")
async def update_website(website_id: UUID, website_data: WebsiteUpdate):
    """Update website settings"""
    # TODO: Implement with actual database
    return {"message": "Website updated"}


@router.delete("/{website_id}")
async def delete_website(website_id: UUID):
    """Remove website connection"""
    # TODO: Implement with actual database
    return {"message": "Website deleted"}


@router.post("/{website_id}/test", response_model=WebsiteTestResponse)
async def test_connection(website_id: UUID):
    """Test website connection"""
    # TODO: Implement with actual database retrieval
    
    # For demo, return success
    return {
        "success": True,
        "message": "Connection successful",
        "details": {
            "response_time_ms": 150,
            "api_version": "v2"
        }
    }


@router.get("/{website_id}/content")
async def list_content(
    website_id: UUID,
    content_type: str = "post",
    limit: int = 50,
    offset: int = 0
):
    """List available content from website"""
    # TODO: Implement with actual database and connector
    return {
        "items": [],
        "total": 0,
        "limit": limit,
        "offset": offset
    }


@router.get("/{website_id}/content/{content_id}")
async def get_content(website_id: UUID, content_type: str, content_id: str):
    """Get specific content item"""
    # TODO: Implement with actual database and connector
    raise HTTPException(status_code=404, detail="Content not found")


@router.post("/{website_id}/sync")
async def sync_website(website_id: UUID, background_tasks: BackgroundTasks):
    """Sync website content (background task)"""
    # TODO: Implement sync functionality
    return {"message": "Sync started", "status": "in_progress"}