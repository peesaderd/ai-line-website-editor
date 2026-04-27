"""Connectors factory"""

from typing import Dict, Any, Optional
from src.connectors.base import BaseConnector
from src.connectors.wordpress import WordPressConnector


def get_connector(
    website_type: str,
    credentials: Dict[str, Any],
    settings: Optional[Dict[str, Any]] = None
) -> BaseConnector:
    """
    Factory function to get appropriate connector
    
    Args:
        website_type: Type of website (wordpress, shopify, static, custom)
        credentials: Credentials dictionary
        settings: Additional settings
        
    Returns:
        Appropriate connector instance
    """
    connectors = {
        "wordpress": WordPressConnector,
        # Add more connectors as they are implemented:
        # "shopify": ShopifyConnector,
        # "static": StaticSiteConnector,
        # "custom": CustomAPIConnector,
    }
    
    connector_class = connectors.get(website_type.lower())
    
    if not connector_class:
        raise ValueError(f"Unsupported website type: {website_type}")
    
    return connector_class(credentials, settings)


def get_connector_types() -> list:
    """Get list of supported website types"""
    return ["wordpress", "shopify", "static", "custom"]