"""Main AI Agent that orchestrates all components"""

import json
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

from .llm.ollama_client import OllamaClient
from .llm.prompts import AGENT_SYSTEM_PROMPT, PREVIEW_GENERATION_PROMPT
from .intent.classifier import IntentClassifier, Intent, IntentResult
from .safety.filter import SafetyFilter, SafetyResult, SafetyLevel


@dataclass
class AgentResult:
    """Result from AI Agent"""
    success: bool
    intent: Optional[Intent] = None
    action: Optional[Dict[str, Any]] = None
    safety: Optional[SafetyResult] = None
    preview_message: Optional[str] = None
    error_message: Optional[str] = None
    suggested_workflow: str = "confirm"
    confidence: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


class AIAgent:
    """
    AI Agent for LINE-based Website Content Editing
    
    Flow:
    1. Receive message from LINE
    2. Classify intent
    3. Extract content details
    4. Check safety
    5. Generate preview
    6. Return result for workflow processing
    """

    def __init__(
        self,
        llm_client: Optional[OllamaClient] = None,
        intent_classifier: Optional[IntentClassifier] = None,
        safety_filter: Optional[SafetyFilter] = None
    ):
        self.llm = llm_client or OllamaClient()
        self.intent_classifier = intent_classifier or IntentClassifier(self.llm)
        self.safety_filter = safety_filter or SafetyFilter(self.llm)

    async def process(
        self,
        message: str,
        website_type: str = "wordpress",
        available_content: Optional[list] = None,
        user_context: Optional[Dict[str, Any]] = None
    ) -> AgentResult:
        """
        Process user message and return actionable result
        
        Args:
            message: User message from LINE
            website_type: Type of connected website
            available_content: List of available content types
            user_context: Additional user context
            
        Returns:
            AgentResult with parsed action and preview
        """
        try:
            # 1. Classify Intent
            intent_result = self.intent_classifier.classify(
                message=message,
                website_type=website_type,
                available_content=available_content
            )

            # Handle HELP intent
            if intent_result.intent == Intent.HELP:
                return AgentResult(
                    success=True,
                    intent=Intent.HELP,
                    preview_message=self._get_help_message(),
                    suggested_workflow="none"
                )

            # Handle UNKNOWN intent
            if intent_result.intent == Intent.UNKNOWN:
                return AgentResult(
                    success=False,
                    intent=Intent.UNKNOWN,
                    error_message="ไม่สามารถเข้าใจคำสั่ง กรุณาลองใหม่อีกครั้ง",
                    confidence=intent_result.confidence
                )

            # 2. Extract Content Details
            if intent_result.action is None:
                content_result = self.intent_classifier.extract_content(
                    message=message,
                    intent=intent_result.intent,
                    website_type=website_type
                )
                intent_result.target = content_result.target
                intent_result.action = content_result.action
                intent_result.new_value = content_result.new_value
                intent_result.original_value = content_result.original_value
                intent_result.params = content_result.params

            # 3. Build Action Object
            action = {
                "type": intent_result.intent.value,
                "target": intent_result.target,
                "new_value": intent_result.new_value,
                "original_value": intent_result.original_value,
                "params": intent_result.params or {}
            }

            # 4. Safety Check
            safety_result = self.safety_filter.check(
                intent=intent_result.intent.value,
                action=action,
                website_type=website_type
            )

            if not safety_result.passed:
                return AgentResult(
                    success=False,
                    intent=intent_result.intent,
                    safety=safety_result,
                    error_message=safety_result.block_reason or "คำสั่งนี้ถูกบล็อกเพื่อความปลอดภัย",
                    suggested_workflow="blocked"
                )

            # 5. Generate Preview
            preview_message = await self._generate_preview(
                intent=intent_result,
                action=action,
                website_type=website_type
            )

            # 6. Determine Workflow
            workflow = self._determine_workflow(
                intent=intent_result.intent,
                safety=safety_result,
                user_context=user_context
            )

            return AgentResult(
                success=True,
                intent=intent_result.intent,
                action=action,
                safety=safety_result,
                preview_message=preview_message,
                suggested_workflow=workflow,
                confidence=intent_result.confidence,
                metadata={
                    "original_message": message,
                    "safety_warnings": safety_result.warnings
                }
            )

        except Exception as e:
            return AgentResult(
                success=False,
                error_message=f"เกิดข้อผิดพลาด: {str(e)}",
                confidence=0.0
            )

    async def _generate_preview(
        self,
        intent: IntentResult,
        action: Dict[str, Any],
        website_type: str
    ) -> str:
        """Generate preview message for user confirmation"""
        try:
            prompt = PREVIEW_GENERATION_PROMPT.format(
                target=action.get("target", "未知"),
                action=action.get("type", ""),
                original_value=str(action.get("original_value", "")),
                new_value=str(action.get("new_value", "")),
                website_type=website_type
            )

            preview = self.llm.generate(
                prompt=prompt,
                system="สร้าง Preview ที่อ่านง่ายสำหรับ LINE"
            )

            # Add safety warnings if any
            if intent.action and action.get("new_value"):
                return preview

            return preview

        except Exception:
            # Fallback preview
            return self._create_fallback_preview(action)

    def _create_fallback_preview(self, action: Dict[str, Any]) -> str:
        """Create basic preview without LLM"""
        action_type = action.get("type", "")
        
        previews = {
            "UPDATE_TEXT": "📝 แก้ไขข้อความ",
            "UPDATE_PRICE": "💰 แก้ไขราคา",
            "CREATE_PRODUCT": "🆕 สร้างสินค้าใหม่",
            "DELETE_CONTENT": "🗑️ ลบเนื้อหา",
            "UPLOAD_IMAGE": "🖼️ อัพโหลดรูปภาพ",
            "BOOKING_MANAGE": "📅 จัดการการจอง",
            "QUERY_INFO": "🔍 ค้นหาข้อมูล",
        }

        target = action.get("target", "รายการ")
        new_value = action.get("new_value", "")

        base_preview = previews.get(action_type, "📋 ดำเนินการ")
        
        if new_value:
            return f"{base_preview}\n\n🎯 Target: {target}\n📝 ค่าใหม่: {new_value[:100]}..."

        return f"{base_preview}\n\n🎯 Target: {target}"

    def _determine_workflow(
        self,
        intent: Intent,
        safety: SafetyResult,
        user_context: Optional[Dict[str, Any]]
    ) -> str:
        """Determine appropriate workflow based on context"""
        # Blocked actions require manual review
        if safety.level == SafetyLevel.BLOCKED:
            return "review"

        # High-risk actions need confirmation
        if safety.requires_confirmation or safety.warnings:
            return "confirm"

        # High-impact intents need confirmation
        high_impact_intents = [
            Intent.DELETE_CONTENT,
            Intent.CREATE_PRODUCT,
        ]

        if intent in high_impact_intents:
            return "confirm"

        # User preference override (if available)
        if user_context and user_context.get("preferred_workflow"):
            return user_context["preferred_workflow"]

        # Default
        return "confirm"

    def _get_help_message(self) -> str:
        """Get help message for users"""
        return """📚 คำสั่งที่รองรับ:

📝 **แก้ไขข้อความ**
"เปลี่ยนหัวข้อหน้าเกี่ยวกับเป็น..."
"แก้ไขเนื้อหา product X เป็น..."

💰 **แก้ไขราคา**
"เปลี่ยนราคา [สินค้า] เป็น [ราคา]"
"ลดราคา 10%"

🆕 **สร้างสินค้าใหม่**
"เพิ่มสินค้าใหม่ [ชื่อ] [ราคา]"

🖼️ **อัพโหลดรูป**
"เปลี่ยนรูป [สินค้า/หน้า]"

🗑️ **ลบเนื้อหา**
"ลบ [สินค้า/หน้า/โพสต์]"

🔍 **ค้นหาข้อมูล**
"ดูรายการสินค้า"
"เช็คสถานะ order"

---
💡 พิมพ์ /help เพื่อดูคำสั่งทั้งหมด
⚙️ พิมพ์ /workflow เพื่อตั้งค่าโหมดการทำงาน"""

    async def chat(
        self,
        message: str,
        history: Optional[list] = None,
        **kwargs
    ) -> str:
        """Simple chat interface"""
        result = await self.process(message, **kwargs)
        
        if not result.success:
            return result.error_message

        if result.intent == Intent.HELP:
            return result.preview_message

        return result.preview_message