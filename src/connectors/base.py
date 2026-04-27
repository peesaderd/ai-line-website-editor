"""Base connector interface for website integrations"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum


class ContentType(Enum):
    """Supported content types"""
    POST = "post"
    PAGE = "page"
    PRODUCT = "product"
    IMAGE = "image"
    CATEGORY = "category"
    TAG = "tag"
    ORDER = "order"
    CUSTOM = "custom"


@dataclass
class ContentItem:
    """Content item representation"""
    id: str
    type: ContentType
    title: str
    content: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    status: str = "published"
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


@dataclass
class ConnectorResult:
    """Result from connector operation"""
    success: bool
    data: Optional[Any] = None
    error_message: Optional[str] = None
    affected_items: List[Dict[str, Any]] = None


class BaseConnector(ABC):
    """
    Base class for website connectors
    
    Each connector implements CRUD operations for a specific CMS/website type.
    """

    def __init__(self, credentials: Dict[str, Any], settings: Optional[Dict[str, Any]] = None):
        """
        Initialize connector with credentials
        
        Args:
            credentials: Encrypted credentials dictionary
            settings: Additional settings
        """
        self.credentials = credentials
        self.settings = settings or {}

    @abstractmethod
    async def test_connection(self) -> bool:
        """Test if connection is valid"""
        pass

    @abstractmethod
    async def list_content(
        self,
        content_type: ContentType,
        limit: int = 50,
        offset: int = 0
    ) -> List[ContentItem]:
        """List available content"""
        pass

    @abstractmethod
    async def get_content(
        self,
        content_type: ContentType,
        content_id: str
    ) -> Optional[ContentItem]:
        """Get specific content item"""
        pass

    @abstractmethod
    async def create_content(
        self,
        content_type: ContentType,
        data: Dict[str, Any]
    ) -> ConnectorResult:
        """Create new content"""
        pass

    @abstractmethod
    async def update_content(
        self,
        content_type: ContentType,
        content_id: str,
        data: Dict[str, Any]
    ) -> ConnectorResult:
        """Update existing content"""
        pass

    @abstractmethod
    async def delete_content(
        self,
        content_type: ContentType,
        content_id: str
    ) -> ConnectorResult:
        """Delete content"""
        pass

    async def upload_media(
        self,
        file_data: bytes,
        filename: str,
        mime_type: str
    ) -> ConnectorResult:
        """Upload media file (default implementation)"""
        return ConnectorResult(
            success=False,
            error_message="Upload not supported for this connector"
        )

    async def search_content(
        self,
        query: str,
        content_type: Optional[ContentType] = None
    ) -> List[ContentItem]:
        """Search content (default implementation)"""
        return []

    async def get_snapshots(
        self,
        content_type: ContentType,
        content_id: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get content snapshots for rollback"""
        return []

    def get_supported_content_types(self) -> List[ContentType]:
        """Return list of supported content types"""
        return [
            ContentType.POST,
            ContentType.PAGE,
            ContentType.PRODUCT,
            ContentType.IMAGE,
        ]

    def get_capabilities(self) -> Dict[str, bool]:
        """Return connector capabilities"""
        return {
            "create": True,
            "read": True,
            "update": True,
            "delete": True,
            "upload_media": False,
            "search": True,
            "rollback": False,
        }