"""LINE Bot Gateway - Webhook receiver and message handler"""

import json
import hmac
import hashlib
import time
from typing import Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

import httpx
from fastapi import APIRouter, Request, HTTPException, Header
from fastapi.responses import JSONResponse

from src.config import get_settings


class EventType(Enum):
    """LINE event types"""
    MESSAGE = "message"
    FOLLOW = "follow"
    UNFOLLOW = "unfollow"
    JOIN = "join"
    LEAVE = "leave"
    POSTBACK = "postback"
    BEACON = "beacon"


@dataclass
class LINEEvent:
    """Parsed LINE event"""
    type: str
    timestamp: int
    source_type: str  # user, group, room
    source_id: str
    reply_token: str
    data: Dict[str, Any]


class LINEBotGateway:
    """
    LINE Messaging API Gateway
    
    Handles:
    - Webhook verification
    - Event parsing
    - Message sending
    - Rich menu management
    """

    def __init__(
        self,
        channel_secret: Optional[str] = None,
        channel_token: Optional[str] = None
    ):
        settings = get_settings()
        self.channel_secret = channel_secret or settings.LINE_CHANNEL_SECRET
        self.channel_token = channel_token or settings.LINE_CHANNEL_TOKEN
        self.api_url = "https://api.line.me/v2"

    def verify_signature(self, body: bytes, signature: str) -> bool:
        """Verify LINE webhook signature"""
        if not self.channel_secret:
            return True  # Skip in dev mode
        
        hash_value = hmac.new(
            self.channel_secret.encode("utf-8"),
            body,
            hashlib.sha256
        ).digest()
        
        expected_signature = hash_value.hex()
        return hmac.compare_digest(expected_signature, signature)

    async def parse_events(self, body: bytes) -> list[LINEEvent]:
        """Parse LINE webhook body to events"""
        try:
            data = json.loads(body)
            events = data.get("events", [])
            
            return [
                LINEEvent(
                    type=event.get("type", ""),
                    timestamp=event.get("timestamp", 0),
                    source_type=event.get("source", {}).get("type", ""),
                    source_id=self._get_source_id(event.get("source", {})),
                    reply_token=event.get("replyToken", ""),
                    data=event
                )
                for event in events
            ]
        except Exception:
            return []

    def _get_source_id(self, source: Dict[str, Any]) -> str:
        """Extract source ID from event source"""
        source_type = source.get("type", "")
        if source_type == "user":
            return source.get("userId", "")
        elif source_type == "group":
            return source.get("groupId", "")
        elif source_type == "room":
            return source.get("roomId", "")
        return ""

    async def reply_message(self, reply_token: str, messages: list[Dict[str, Any]]) -> bool:
        """Reply to LINE user"""
        if not self.channel_token:
            return False

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.api_url}/bot/message/reply",
                    headers={
                        "Authorization": f"Bearer {self.channel_token}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "replyToken": reply_token,
                        "messages": messages
                    }
                )
                return response.status_code == 200
        except Exception:
            return False

    async def push_message(self, user_id: str, messages: list[Dict[str, Any]]) -> bool:
        """Push message to LINE user"""
        if not self.channel_token:
            return False

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.api_url}/bot/message/push",
                    headers={
                        "Authorization": f"Bearer {self.channel_token}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "to": user_id,
                        "messages": messages
                    }
                )
                return response.status_code == 200
        except Exception:
            return False

    async def get_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get LINE user profile"""
        if not self.channel_token:
            return None

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.api_url}/bot/profile/{user_id}",
                    headers={
                        "Authorization": f"Bearer {self.channel_token}"
                    }
                )
                if response.status_code == 200:
                    return response.json()
        except Exception:
            pass
        
        return None

    async def create_rich_menu(
        self,
        name: str,
        chat_bar_text: str,
        areas: list[Dict[str, Any]]
    ) -> Optional[str]:
        """Create rich menu"""
        if not self.channel_token:
            return None

        rich_menu = {
            "size": {"width": 2500, "height": 843},
            "selected": True,
            "name": name,
            "chatBarText": chat_bar_text,
            "areas": areas
        }

        try:
            async with httpx.AsyncClient() as client:
                # Create rich menu
                response = await client.post(
                    f"{self.api_url}/bot/richmenu",
                    headers={
                        "Authorization": f"Bearer {self.channel_token}",
                        "Content-Type": "application/json"
                    },
                    json=rich_menu
                )
                
                if response.status_code == 200:
                    return response.json().get("richMenuId")
        except Exception:
            pass
        
        return None

    async def link_rich_menu(self, user_id: str, rich_menu_id: str) -> bool:
        """Link rich menu to user"""
        if not self.channel_token:
            return False

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.api_url}/bot/user/{user_id}/richmenu/{rich_menu_id}",
                    headers={
                        "Authorization": f"Bearer {self.channel_token}"
                    }
                )
                return response.status_code == 200
        except Exception:
            return False


# FastAPI router for webhook
router = APIRouter(prefix="/webhook", tags=["LINE"])

line_gateway = LINEBotGateway()


@router.post("/line")
async def line_webhook(
    request: Request,
    x_line_signature: Optional[str] = Header(None)
):
    """LINE webhook endpoint"""
    body = await request.body()
    
    # Verify signature
    if x_line_signature and not line_gateway.verify_signature(body, x_line_signature):
        raise HTTPException(status_code=403, detail="Invalid signature")
    
    # Parse events
    events = await line_gateway.parse_events(body)
    
    # Process events (will be handled by event handler)
    from src.bot.handlers.message_handler import MessageHandler
    handler = MessageHandler()
    
    for event in events:
        await handler.handle(event)
    
    return {"status": "ok"}


@router.get("/line")
async def line_webhook_get():
    """LINE webhook verification GET endpoint"""
    return {"status": "webhook verified"}


def create_text_message(text: str) -> Dict[str, Any]:
    """Create text message payload"""
    return {
        "type": "text",
        "text": text
    }


def create_flex_message(alt_text: str, contents: Dict[str, Any]) -> Dict[str, Any]:
    """Create flex message payload"""
    return {
        "type": "flex",
        "altText": alt_text,
        "contents": contents
    }


def create_confirm_template(
    text: str,
    confirm_actions: list
) -> Dict[str, Any]:
    """Create confirm template"""
    return {
        "type": "template",
        "altText": text,
        "template": {
            "type": "confirm",
            "text": text,
            "actions": confirm_actions
        }
    }