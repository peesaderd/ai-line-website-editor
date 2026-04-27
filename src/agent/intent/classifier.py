"""Intent classifier using LLM"""

import json
import re
from typing import Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

from .llm.ollama_client import OllamaClient
from .llm.prompts import INTENT_CLASSIFICATION_PROMPT, CONTENT_EXTRACTION_PROMPT


class Intent(Enum):
    """Supported intents"""
    UPDATE_TEXT = "UPDATE_TEXT"
    UPDATE_PRICE = "UPDATE_PRICE"
    CREATE_PRODUCT = "CREATE_PRODUCT"
    DELETE_CONTENT = "DELETE_CONTENT"
    UPLOAD_IMAGE = "UPLOAD_IMAGE"
    BOOKING_MANAGE = "BOOKING_MANAGE"
    QUERY_INFO = "QUERY_INFO"
    HELP = "HELP"
    UNKNOWN = "UNKNOWN"


@dataclass
class IntentResult:
    """Result of intent classification"""
    intent: Intent
    confidence: float
    reasoning: str
    action: Optional[Dict[str, Any]] = None
    target: Optional[str] = None
    new_value: Optional[Any] = None
    original_value: Optional[Any] = None
    params: Optional[Dict[str, Any]] = None


class IntentClassifier:
    """Classifies user intent from messages"""

    def __init__(self, llm_client: Optional[OllamaClient] = None):
        self.llm = llm_client or OllamaClient()

    def classify(
        self,
        message: str,
        website_type: str = "wordpress",
        available_content: Optional[list] = None
    ) -> IntentResult:
        """Classify intent from user message"""
        available_content = available_content or [
            "posts", "pages", "products", "images", "categories"
        ]

        # Build prompt
        prompt = INTENT_CLASSIFICATION_PROMPT.format(
            message=message,
            website_type=website_type,
            available_content=", ".join(available_content)
        )

        try:
            # Call LLM
            response = self.llm.generate(
                prompt=prompt,
                system="คุณเป็น AI ที่จำแนก Intent จากข้อความ ตอบเฉพาะ JSON เท่านั้น"
            )

            # Parse response
            result = json.loads(self._extract_json(response))

            intent_str = result.get("intent", "UNKNOWN")
            intent = self._parse_intent(intent_str)

            return IntentResult(
                intent=intent,
                confidence=result.get("confidence", 0.0),
                reasoning=result.get("reasoning", "")
            )

        except Exception as e:
            # Fallback to rule-based classification
            return self._rule_based_classify(message)

    def _parse_intent(self, intent_str: str) -> Intent:
        """Parse intent string to enum"""
        try:
            return Intent(intent_str)
        except ValueError:
            return Intent.UNKNOWN

    def _extract_json(self, text: str) -> str:
        """Extract JSON from text response"""
        # Try to find JSON in the response
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            return json_match.group()
        return text

    def _rule_based_classify(self, message: str) -> IntentResult:
        """Fallback rule-based classification"""
        message_lower = message.lower()

        # Price-related keywords
        if any(kw in message_lower for kw in ["ราคา", "price", "ลด", "เพิ่ม"]):
            if "ลบ" in message_lower or "remove" in message_lower:
                return IntentResult(
                    intent=Intent.DELETE_CONTENT,
                    confidence=0.8,
                    reasoning="Rule-based: detected price deletion keywords"
                )
            return IntentResult(
                intent=Intent.UPDATE_PRICE,
                confidence=0.85,
                reasoning="Rule-based: detected price-related keywords"
            )

        # Creation keywords
        if any(kw in message_lower for kw in ["เพิ่ม", "สร้าง", "new", "create"]):
            return IntentResult(
                intent=Intent.CREATE_PRODUCT,
                confidence=0.8,
                reasoning="Rule-based: detected creation keywords"
            )

        # Deletion keywords
        if any(kw in message_lower for kw in ["ลบ", "delete", "remove", "ทำลาย"]):
            return IntentResult(
                intent=Intent.DELETE_CONTENT,
                confidence=0.85,
                reasoning="Rule-based: detected deletion keywords"
            )

        # Image keywords
        if any(kw in message_lower for kw in ["รูป", "image", "photo", "อัพ", "upload"]):
            return IntentResult(
                intent=Intent.UPLOAD_IMAGE,
                confidence=0.85,
                reasoning="Rule-based: detected image-related keywords"
            )

        # Help keywords
        if any(kw in message_lower for kw in ["ช่วย", "help", "คำสั่ง", "command"]):
            return IntentResult(
                intent=Intent.HELP,
                confidence=0.9,
                reasoning="Rule-based: detected help keywords"
            )

        # Query keywords
        if any(kw in message_lower for kw in ["ดู", "แสดง", "list", "show", "เช็ค"]):
            return IntentResult(
                intent=Intent.QUERY_INFO,
                confidence=0.7,
                reasoning="Rule-based: detected query keywords"
            )

        # Default to text update
        return IntentResult(
            intent=Intent.UPDATE_TEXT,
            confidence=0.6,
            reasoning="Rule-based: default to text update"
        )

    def extract_content(
        self,
        message: str,
        intent: Intent,
        website_type: str = "wordpress"
    ) -> IntentResult:
        """Extract content details from message"""
        prompt = CONTENT_EXTRACTION_PROMPT.format(
            message=message,
            intent=intent.value
        )

        try:
            response = self.llm.generate(
                prompt=prompt,
                system="ดึงข้อมูลจากข้อความ ตอบเป็น JSON เท่านั้น"
            )

            result = json.loads(self._extract_json(response))

            return IntentResult(
                intent=intent,
                confidence=1.0,
                reasoning="",
                target=result.get("target"),
                action=result.get("action"),
                new_value=result.get("new_value"),
                original_value=result.get("original_value"),
                params=result.get("params", {})
            )

        except Exception as e:
            return IntentResult(
                intent=intent,
                confidence=0.5,
                reasoning=f"Extraction failed: {str(e)}"
            )