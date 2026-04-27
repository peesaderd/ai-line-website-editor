"""Message Handler for LINE events"""

from typing import Dict, Any, Optional
from src.bot.line_gateway import LINEEvent, line_gateway
from src.agent.agent import AIAgent
from src.workflow.engine import WorkflowEngine, WorkflowMode


class MessageHandler:
    """
    Handles LINE message events
    
    Flow:
    1. Receive message from LINE
    2. Check if command (/) or regular message
    3. Process through AI Agent
    4. Handle workflow
    5. Reply to user
    """

    def __init__(self):
        self.ai_agent = AIAgent()
        self.workflow_engine = WorkflowEngine()
        self._command_handlers = {
            "/help": self._handle_help,
            "/status": self._handle_status,
            "/list": self._handle_list,
            "/workflow": self._handle_workflow,
            "/approve": self._handle_approve,
            "/reject": self._handle_reject,
            "/pending": self._handle_pending,
        }

    async def handle(self, event: LINEEvent) -> bool:
        """Handle LINE event"""
        try:
            if event.type == "message":
                return await self._handle_message(event)
            elif event.type == "postback":
                return await self._handle_postback(event)
            elif event.type == "follow":
                return await self._handle_follow(event)
            return True
        except Exception as e:
            await self._reply_error(event.reply_token, str(e))
            return False

    async def _handle_message(self, event: LINEEvent) -> bool:
        """Handle text message"""
        # Get message data
        message_data = event.data.get("message", {})
        text = message_data.get("content", "")
        user_id = event.source_id

        # Check if command
        if text.startswith("/"):
            return await self._handle_command(event, text, user_id)

        # Regular message - process through AI
        return await self._handle_ai_request(event, text, user_id)

    async def _handle_command(self, event: LINEEvent, text: str, user_id: str) -> bool:
        """Handle command messages"""
        parts = text.split(" ", 1)
        command = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        handler = self._command_handlers.get(command)
        if handler:
            return await handler(event, args, user_id)

        # Unknown command
        await self._reply_text(
            event.reply_token,
            f"ไม่รู้จักคำสั่ง: {command}\nพิมพ์ /help เพื่อดูคำสั่งทั้งหมด"
        )
        return True

    async def _handle_ai_request(
        self,
        event: LINEEvent,
        message: str,
        user_id: str
    ) -> bool:
        """Process message through AI Agent"""
        # TODO: Get user's website config from database
        website_type = "wordpress"

        # Process through AI
        result = await self.ai_agent.process(
            message=message,
            website_type=website_type
        )

        if not result.success:
            await self._reply_text(event.reply_token, result.error_message)
            return True

        # Handle HELP intent
        if result.intent and result.intent.value == "HELP":
            await self._reply_text(event.reply_token, result.preview_message)
            return True

        # Generate preview message
        preview = result.preview_message or "ดำเนินการต่อไป?"

        # Add confirmation buttons for non-AUTO mode
        if result.suggested_workflow != "auto":
            confirm_message = self._create_confirm_message(
                preview=preview,
                command_id=result.metadata.get("command_id", "")
            )
            await self._reply_flex(event.reply_token, confirm_message)
        else:
            await self._reply_text(event.reply_token, preview)

        return True

    async def _handle_help(self, event: LINEEvent, args: str, user_id: str) -> bool:
        """Handle /help command"""
        help_text = """📚 คำสั่งที่รองรับ:

🔧 **คำสั่งทั่วไป**
/help - แสดงความช่วยเหลือ
/status - สถานะการเชื่อมต่อ
/list - แสดง website ที่เชื่อมต่อ

⚙️ **คำสั่ง Workflow**
/workflow [mode] - ตั้งค่าโหมด (auto/confirm/review)
/pending - แสดงคำสั่งรอดำเนินการ

✅ **อนุมัติ/ปฏิเสธ**
/approve [id] - อนุมัติคำสั่ง
/reject [id] [เหตุผล] - ปฏิเสธคำสั่ง

---
💬 **ข้อความปกติ**
พิมพ์คำสั่งที่ต้องการได้เลย เช่น:
"เปลี่ยนราคาสินค้า X เป็น 500 บาท"
"เพิ่มโพสต์ใหม่เรื่อง..."
"""
        await self._reply_text(event.reply_token, help_text)
        return True

    async def _handle_status(self, event: LINEEvent, args: str, user_id: str) -> bool:
        """Handle /status command"""
        # TODO: Check actual connection status
        status_text = """📊 สถานะระบบ:

✅ AI Agent: พร้อมใช้งาน
✅ LINE Bot: เชื่อมต่อแล้ว
⏳ Ollama: กำลังตรวจสอบ...
✅ Website: เชื่อมต่อแล้ว (WordPress)

🕐 อัพเดทล่าสุด: เมื่อกี้
"""
        await self._reply_text(event.reply_token, status_text)
        return True

    async def _handle_list(self, event: LINEEvent, args: str, user_id: str) -> bool:
        """Handle /list command"""
        # TODO: Get actual website list from database
        list_text = """🌐 Website ที่เชื่อมต่อ:

1. 🏢 My Business Website
   Type: WordPress
   Status: ✅ เชื่อมต่อ
   
2. 🛒 My Shop
   Type: WooCommerce
   Status: ✅ เชื่อมต่อ

---
พิมพ์ /help เพื่อดูคำสั่งทั้งหมด
"""
        await self._reply_text(event.reply_token, list_text)
        return True

    async def _handle_workflow(self, event: LINEEvent, args: str, user_id: str) -> bool:
        """Handle /workflow command"""
        mode = args.strip().lower() or "confirm"
        
        modes = {
            "auto": "🔴 AUTO - ดำเนินการทันที (ไม่แนะนำ)",
            "confirm": "🟡 CONFIRM - ยืนยันก่อนทำ (แนะนำ)",
            "review": "🟢 REVIEW - ตรวจสอบก่อนอนุมัติ",
            "multi": "🔵 MULTI - ต้องมีหลายคนอนุมัติ"
        }

        if mode in modes:
            text = f"""⚙️ เปลี่ยน Workflow Mode เป็น:

{modes[mode]}

✅ บันทึกเรียบร้อย"""
        else:
            text = """⚙️ Workflow Modes:

🔴 /workflow auto - ทำทันที
🟡 /workflow confirm - ยืนยันก่อน (แนะนำ)
🟢 /workflow review - ตรวจสอบก่อน
🔵 /workflow multi - หลายคนอนุมัติ"""

        await self._reply_text(event.reply_token, text)
        return True

    async def _handle_approve(self, event: LINEEvent, args: str, user_id: str) -> bool:
        """Handle /approve command"""
        if not args:
            await self._reply_text(
                event.reply_token,
                "กรุณาระบุ ID คำสั่ง\nตัวอย่าง: /approve abc123"
            )
            return True

        await self._reply_text(
            event.reply_token,
            f"✅ อนุมัติคำสั่ง {args} เรียบร้อย\nกำลังดำเนินการ..."
        )
        return True

    async def _handle_reject(self, event: LINEEvent, args: str, user_id: str) -> bool:
        """Handle /reject command"""
        if not args:
            await self._reply_text(
                event.reply_token,
                "กรุณาระบุ ID คำสั่ง\nตัวอย่าง: /reject abc123"
            )
            return True

        parts = args.split(" ", 1)
        cmd_id = parts[0]
        reason = parts[1] if len(parts) > 1 else ""

        await self._reply_text(
            event.reply_token,
            f"❌ ปฏิเสธคำสั่ง {cmd_id}\nเหตุผล: {reason or 'ไม่ระบุ'}"
        )
        return True

    async def _handle_pending(self, event: LINEEvent, args: str, user_id: str) -> bool:
        """Handle /pending command"""
        # TODO: Get actual pending commands
        pending_text = """📋 คำสั่งรอดำเนินการ:

ไม่มีคำสั่งรอดำเนินการ

---
💡 พิมพ์ /help เพื่อดูคำสั่งทั้งหมด
"""
        await self._reply_text(event.reply_token, pending_text)
        return True

    async def _handle_postback(self, event: LINEEvent) -> bool:
        """Handle postback events (button clicks)"""
        postback_data = event.data.get("postback", {}).get("data", "")
        
        if postback_data.startswith("action:"):
            action, cmd_id = postback_data.split(":", 1)
            
            if action == "confirm":
                await self._reply_text(
                    event.reply_token,
                    f"✅ ยืนยันคำสั่ง {cmd_id}\nกำลังดำเนินการ..."
                )
            elif action == "cancel":
                await self._reply_text(
                    event.reply_token,
                    f"❌ ยกเลิกคำสั่ง {cmd_id}"
                )
            elif action == "edit":
                await self._reply_text(
                    event.reply_token,
                    f"📝 แก้ไขคำสั่ง {cmd_id}\nกรุณาพิมพ์คำสั่งใหม่"
                )

        return True

    async def _handle_follow(self, event: LINEEvent) -> bool:
        """Handle follow event"""
        welcome_text = """👋 ยินดีต้อนรับ!

คุณสามารถแก้ไข Website ได้โดยส่งข้อความมาหาผม

📝 ตัวอย่างคำสั่ง:
• "เปลี่ยนราคาสินค้า X เป็น 500"
• "เพิ่มโพสต์ใหม่เรื่องบริการ"
• "ดูรายการสินค้า"

พิมพ์ /help เพื่อดูคำสั่งทั้งหมด
"""
        await self._reply_text(event.reply_token, welcome_text)
        return True

    async def _reply_text(self, reply_token: str, text: str) -> bool:
        """Reply with text message"""
        return await line_gateway.reply_message(
            reply_token,
            [{"type": "text", "text": text}]
        )

    async def _reply_flex(self, reply_token: str, flex_content: Dict[str, Any]) -> bool:
        """Reply with flex message"""
        return await line_gateway.reply_message(
            reply_token,
            [{
                "type": "flex",
                "altText": "รอการยืนยัน",
                "contents": flex_content
            }]
        )

    async def _reply_error(self, reply_token: str, error: str) -> bool:
        """Reply with error message"""
        return await self._reply_text(
            reply_token,
            f"❌ เกิดข้อผิดพลาด\n{error}\n\nกรุณาลองใหม่อีกครั้ง"
        )

    def _create_confirm_message(
        self,
        preview: str,
        command_id: str
    ) -> Dict[str, Any]:
        """Create confirmation flex message"""
        return {
            "type": "bubble",
            "body": {
                "type": "box",
                "layout": "vertical",
                "contents": [
                    {
                        "type": "text",
                        "text": "📋 รอการยืนยัน",
                        "weight": "bold",
                        "size": "lg"
                    },
                    {
                        "type": "text",
                        "text": preview[:500] if len(preview) > 500 else preview,
                        "margin": "md"
                    }
                ]
            },
            "footer": {
                "type": "box",
                "layout": "horizontal",
                "spacing": "sm",
                "contents": [
                    {
                        "type": "button",
                        "style": "primary",
                        "action": {
                            "type": "postback",
                            "label": "✅ ยืนยัน",
                            "data": f"action:confirm:{command_id}",
                            "displayText": "✅ ยืนยัน"
                        }
                    },
                    {
                        "type": "button",
                        "style": "secondary",
                        "action": {
                            "type": "postback",
                            "label": "❌ ยกเลิก",
                            "data": f"action:cancel:{command_id}",
                            "displayText": "❌ ยกเลิก"
                        }
                    }
                ]
            }
        }