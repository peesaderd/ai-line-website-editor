"""WordPress Connector for AI Agent"""

import json
import base64
import httpx
from typing import Dict, Any, List, Optional
from urllib.parse import urljoin

from .base import (
    BaseConnector,
    ConnectorResult,
    ContentItem,
    ContentType
)


class WordPressConnector(BaseConnector):
    """
    WordPress REST API Connector
    
    Supports:
    - Posts, Pages CRUD
    - Media upload
    - Categories, Tags
    - WooCommerce (if installed)
    - Custom Post Types (if REST API enabled)
    """

    def __init__(self, credentials: Dict[str, Any], settings: Optional[Dict[str, Any]] = None):
        super().__init__(credentials, settings)
        
        # Extract credentials
        self.site_url = credentials.get("site_url", "").rstrip("/")
        self.username = credentials.get("username", "")
        self.app_password = credentials.get("app_password", "")
        
        # Build auth header
        auth_string = f"{self.username}:{self.app_password}"
        auth_bytes = auth_string.encode("ascii")
        auth_b64 = base64.b64encode(auth_bytes).decode("ascii")
        self.headers = {
            "Authorization": f"Basic {auth_b64}",
            "Content-Type": "application/json"
        }
        
        self._client = httpx.AsyncClient(timeout=30.0)

    async def test_connection(self) -> bool:
        """Test WordPress connection"""
        try:
            response = await self._client.get(
                f"{self.site_url}/wp-json/wp/v2/users/me",
                headers=self.headers
            )
            return response.status_code == 200
        except Exception:
            return False

    async def list_content(
        self,
        content_type: ContentType,
        limit: int = 50,
        offset: int = 0
    ) -> List[ContentItem]:
        """List WordPress content"""
        endpoint = self._get_endpoint(content_type)
        if not endpoint:
            return []

        try:
            params = {
                "per_page": min(limit, 100),
                "offset": offset,
            }
            
            response = await self._client.get(
                f"{self.site_url}{endpoint}",
                headers=self.headers,
                params=params
            )
            
            if response.status_code != 200:
                return []

            items = response.json()
            return [self._parse_item(item, content_type) for item in items]

        except Exception:
            return []

    async def get_content(
        self,
        content_type: ContentType,
        content_id: str
    ) -> Optional[ContentItem]:
        """Get specific WordPress content"""
        endpoint = self._get_endpoint(content_type)
        if not endpoint:
            return None

        try:
            response = await self._client.get(
                f"{self.site_url}{endpoint}/{content_id}",
                headers=self.headers
            )
            
            if response.status_code != 200:
                return None

            return self._parse_item(response.json(), content_type)

        except Exception:
            return None

    async def create_content(
        self,
        content_type: ContentType,
        data: Dict[str, Any]
    ) -> ConnectorResult:
        """Create WordPress content"""
        endpoint = self._get_endpoint(content_type)
        if not endpoint:
            return ConnectorResult(
                success=False,
                error_message=f"Unsupported content type: {content_type.value}"
            )

        try:
            response = await self._client.post(
                f"{self.site_url}{endpoint}",
                headers=self.headers,
                json=data
            )

            if response.status_code in [200, 201]:
                item = response.json()
                return ConnectorResult(
                    success=True,
                    data={"id": item.get("id"), "link": item.get("link")},
                    affected_items=[{"id": item.get("id"), "title": item.get("title", {}).get("rendered")}]
                )
            else:
                return ConnectorResult(
                    success=False,
                    error_message=f"Error {response.status_code}: {response.text}"
                )

        except Exception as e:
            return ConnectorResult(success=False, error_message=str(e))

    async def update_content(
        self,
        content_type: ContentType,
        content_id: str,
        data: Dict[str, Any]
    ) -> ConnectorResult:
        """Update WordPress content"""
        endpoint = self._get_endpoint(content_type)
        if not endpoint:
            return ConnectorResult(
                success=False,
                error_message=f"Unsupported content type: {content_type.value}"
            )

        try:
            # First, get current content for snapshot
            current = await self.get_content(content_type, content_id)
            
            response = await self._client.post(
                f"{self.site_url}{endpoint}/{content_id}",
                headers=self.headers,
                json=data
            )

            if response.status_code == 200:
                item = response.json()
                return ConnectorResult(
                    success=True,
                    data={"id": item.get("id"), "link": item.get("link")},
                    affected_items=[{
                        "id": content_id,
                        "title": item.get("title", {}).get("rendered"),
                        "content_before": current.content if current else None
                    }]
                )
            else:
                return ConnectorResult(
                    success=False,
                    error_message=f"Error {response.status_code}: {response.text}"
                )

        except Exception as e:
            return ConnectorResult(success=False, error_message=str(e))

    async def delete_content(
        self,
        content_type: ContentType,
        content_id: str
    ) -> ConnectorResult:
        """Delete WordPress content"""
        endpoint = self._get_endpoint(content_type)
        if not endpoint:
            return ConnectorResult(
                success=False,
                error_message=f"Unsupported content type: {content_type.value}"
            )

        try:
            # Get content before deletion
            current = await self.get_content(content_type, content_id)
            
            response = await self._client.delete(
                f"{self.site_url}{endpoint}/{content_id}",
                headers=self.headers
            )

            if response.status_code == 200:
                return ConnectorResult(
                    success=True,
                    affected_items=[{
                        "id": content_id,
                        "title": current.title if current else "Unknown"
                    }]
                )
            else:
                return ConnectorResult(
                    success=False,
                    error_message=f"Error {response.status_code}: {response.text}"
                )

        except Exception as e:
            return ConnectorResult(success=False, error_message=str(e))

    async def upload_media(
        self,
        file_data: bytes,
        filename: str,
        mime_type: str
    ) -> ConnectorResult:
        """Upload media to WordPress"""
        try:
            headers = {
                "Authorization": self.headers["Authorization"],
                "Content-Type": mime_type,
                "Content-Disposition": f'attachment; filename="{filename}"'
            }

            response = await self._client.post(
                f"{self.site_url}/wp-json/wp/v2/media",
                headers=headers,
                content=file_data
            )

            if response.status_code in [200, 201]:
                item = response.json()
                return ConnectorResult(
                    success=True,
                    data={
                        "id": item.get("id"),
                        "url": item.get("source_url"),
                        "title": item.get("title", {}).get("rendered")
                    }
                )
            else:
                return ConnectorResult(
                    success=False,
                    error_message=f"Error {response.status_code}: {response.text}"
                )

        except Exception as e:
            return ConnectorResult(success=False, error_message=str(e))

    async def search_content(
        self,
        query: str,
        content_type: Optional[ContentType] = None
    ) -> List[ContentItem]:
        """Search WordPress content"""
        if content_type:
            endpoints = [self._get_endpoint(content_type)]
        else:
            endpoints = ["/wp/v2/posts", "/wp/v2/pages"]

        results = []
        
        for endpoint in endpoints:
            try:
                params = {"search": query, "per_page": 20}
                response = await self._client.get(
                    f"{self.site_url}{endpoint}",
                    headers=self.headers,
                    params=params
                )
                
                if response.status_code == 200:
                    items = response.json()
                    ct = self._infer_content_type(endpoint)
                    results.extend([self._parse_item(item, ct) for item in items])
                    
            except Exception:
                continue

        return results

    def _get_endpoint(self, content_type: ContentType) -> str:
        """Get API endpoint for content type"""
        endpoints = {
            ContentType.POST: "/wp/v2/posts",
            ContentType.PAGE: "/wp/v2/pages",
            ContentType.IMAGE: "/wp/v2/media",
            ContentType.CATEGORY: "/wp/v2/categories",
            ContentType.TAG: "/wp/v2/tags",
        }
        return endpoints.get(content_type, "")

    def _infer_content_type(self, endpoint: str) -> ContentType:
        """Infer content type from endpoint"""
        if "posts" in endpoint:
            return ContentType.POST
        elif "pages" in endpoint:
            return ContentType.PAGE
        elif "media" in endpoint:
            return ContentType.IMAGE
        elif "categories" in endpoint:
            return ContentType.CATEGORY
        elif "tags" in endpoint:
            return ContentType.TAG
        return ContentType.CUSTOM

    def _parse_item(self, data: Dict[str, Any], content_type: ContentType) -> ContentItem:
        """Parse WordPress item to ContentItem"""
        title = data.get("title", {})
        if isinstance(title, dict):
            title = title.get("rendered", "")

        content = data.get("content", {})
        if isinstance(content, dict):
            content = content.get("rendered", "")

        return ContentItem(
            id=str(data.get("id", "")),
            type=content_type,
            title=title,
            content=content,
            metadata=data,
            status=data.get("status", "draft"),
            created_at=data.get("date"),
            updated_at=data.get("modified")
        )

    def get_supported_content_types(self) -> List[ContentType]:
        """Return supported content types"""
        return [
            ContentType.POST,
            ContentType.PAGE,
            ContentType.IMAGE,
            ContentType.CATEGORY,
            ContentType.TAG,
        ]

    async def close(self):
        """Close HTTP client"""
        await self._client.aclose()