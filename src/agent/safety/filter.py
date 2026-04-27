"""Safety filter for AI Agent"""

import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

from .llm.ollama_client import OllamaClient
from .llm.prompts import SAFETY_CHECK_PROMPT


class SafetyLevel(Enum):
    """Safety levels"""
    SAFE = "safe"
    WARNING = "warning"
    BLOCKED = "blocked"


@dataclass
class SafetyResult:
    """Result of safety check"""
    level: SafetyLevel
    passed: bool
    warnings: List[str]
    block_reason: Optional[str] = None
    requires_confirmation: bool = False


class SafetyFilter:
    """Filters and validates actions for safety"""

    # Dangerous patterns that should be blocked
    BLOCKED_PATTERNS = [
        r"drop\s+table",
        r"truncate\s+table",
        r"delete\s+from\s+\*",
        r"rm\s+-rf",
        r"--\s*remove\s*all",
        r"mass\s*delete",
        r"delete\s+everything",
        r"จะลบทั้งหมด",
        r"ลบทุกอย่าง",
        r"admin\s*(password|credential)",
        r"เปลี่ยน\s*admin",
        r"สร้าง\s*admin\s*ใหม่",
    ]

    # Warning patterns
    WARNING_PATTERNS = [
        r"ราคา\s*0?\s*บาท",
        r"price\s*0",
        r"ฟรี\s*ทั้งหมด",
        r"delete.*all",
        r"ราคาต่ำกว่า",
    ]

    def __init__(self, llm_client: Optional[OllamaClient] = None):
        self.llm = llm_client
        self._blocked_patterns = [re.compile(p, re.IGNORECASE) for p in self.BLOCKED_PATTERNS]
        self._warning_patterns = [re.compile(p, re.IGNORECASE) for p in self.WARNING_PATTERNS]

    def check(
        self,
        intent: str,
        action: Dict[str, Any],
        website_type: str = "wordpress"
    ) -> SafetyResult:
        """Check if action is safe"""
        # 1. Pattern-based blocking
        action_str = str(action)
        for pattern in self._blocked_patterns:
            if pattern.search(action_str):
                return SafetyResult(
                    level=SafetyLevel.BLOCKED,
                    passed=False,
                    warnings=[],
                    block_reason="คำสั่งนี้ถูกบล็อกเนื่องจากอาจทำให้ข้อมูลสูญหาย"
                )

        # 2. Warning detection
        warnings = []
        for pattern in self._warning_patterns:
            if pattern.search(action_str):
                warnings.append("⚠️ คำสั่งนี้อาจมีความเสี่ยง กรุณาตรวจสอบอีกครั้ง")

        # 3. LLM-based safety check (if client available)
        if self.llm:
            llm_result = self._llm_safety_check(intent, action, website_type)
            if not llm_result.passed:
                return llm_result
            warnings.extend(llm_result.warnings)

        # 4. Content size check
        if self._check_content_size(action):
            warnings.append("⚠️ เนื้อหามีขนาดใหญ่ อาจใช้เวลานาน")

        # 5. Determine final safety level
        if warnings:
            return SafetyResult(
                level=SafetyLevel.WARNING,
                passed=True,
                warnings=warnings,
                requires_confirmation=True
            )

        return SafetyResult(
            level=SafetyLevel.SAFE,
            passed=True,
            warnings=[]
        )

    def _llm_safety_check(
        self,
        intent: str,
        action: Dict[str, Any],
        website_type: str
    ) -> SafetyResult:
        """Use LLM for advanced safety check"""
        try:
            prompt = SAFETY_CHECK_PROMPT.format(
                intent=intent,
                action=str(action),
                website_type=website_type
            )

            response = self.llm.generate(
                prompt=prompt,
                system="ตรวจสอบความปลอดภัย ตอบเป็น JSON เท่านั้น"
            )

            # Parse response
            import json
            import re
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                passed = result.get("passed", True)
                block_reason = result.get("block_reason")
                
                if not passed and block_reason:
                    return SafetyResult(
                        level=SafetyLevel.BLOCKED,
                        passed=False,
                        warnings=[],
                        block_reason=block_reason
                    )

                return SafetyResult(
                    level=SafetyLevel.SAFE if passed else SafetyLevel.WARNING,
                    passed=passed,
                    warnings=result.get("warnings", [])
                )

        except Exception:
            pass  # Fallback to pattern-based only

        return SafetyResult(
            level=SafetyLevel.SAFE,
            passed=True,
            warnings=[]
        )

    def _check_content_size(self, action: Dict[str, Any]) -> bool:
        """Check if content is too large"""
        new_value = action.get("new_value", "")
        if isinstance(new_value, str) and len(new_value) > 10000:
            return True
        return False