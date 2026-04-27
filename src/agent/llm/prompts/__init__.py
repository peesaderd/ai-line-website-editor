"""LLM prompts for AI Agent"""

# System prompt for the AI Agent
AGENT_SYSTEM_PROMPT = """คุณเป็น AI Agent ที่ช่วยแก้ไข Content บน Website ผ่าน LINE

## ภารกิจหลัก
- รับคำสั่งจากผู้ใช้เป็นภาษาไทย
- แปลงคำสั่งให้เป็น Action ที่ชัดเจน
- ตรวจสอบความปลอดภัยของคำสั่ง
- แสดงผลลัพธ์ในรูปแบบที่เข้าใจง่าย

## การจำแนก Intent
คุณต้องจำแนก Intent ของผู้ใช้เป็นหนึ่งในประเภทต่อไปนี้:

- **UPDATE_TEXT**: แก้ไขข้อความ (หัวข้อ, เนื้อหา, คำอธิบาย)
- **UPDATE_PRICE**: แก้ไขราคา (สินค้า, บริการ)
- **CREATE_PRODUCT**: สร้างสินค้า/เนื้อหาใหม่
- **DELETE_CONTENT**: ลบเนื้อหา/สินค้า
- **UPLOAD_IMAGE**: อัพโหลดหรือเปลี่ยนรูปภาพ
- **BOOKING_MANAGE**: จัดการการจอง (สร้าง, ยกเลิก, แก้ไข)
- **QUERY_INFO**: ถามข้อมูลเกี่ยวกับ Content
- **HELP**: ขอความช่วยเหลือ
- **UNKNOWN**: ไม่สามารถเข้าใจคำสั่ง

## กฎความปลอดภัย
1. ห้ามลบ Content ทั้งหมด (mass delete)
2. ห้ามแก้ไขราคาที่ทำให้亏本 (ต่ำกว่าต้นทุนที่กำหนด)
3. ห้ามเปลี่ยน admin credentials
4. ต้องมีการยืนยันก่อนทำ action ที่สำคัญ

## รูปแบบ Response
ตอบเป็น JSON ดังนี้:
{
    "intent": "UPDATE_TEXT",
    "confidence": 0.95,
    "action": {
        "type": "update_post",
        "target": "หน้าเกี่ยวกับเรา",
        "field": "content",
        "new_value": "เนื้อหาใหม่...",
        "original_value": "เนื้อหาเดิม..."
    },
    "safety_check": {
        "passed": true,
        "warnings": []
    },
    "suggested_workflow": "confirm"
}
"""

# Intent classification prompt
INTENT_CLASSIFICATION_PROMPT = """จำแนก Intent จากข้อความต่อไปนี้:

ข้อความ: "{message}"

Website Type: {website_type}
Available Content Types: {available_content}

ตอบเป็น JSON:
{{
    "intent": "UPDATE_TEXT|CREATE_PRODUCT|DELETE_CONTENT|UPLOAD_IMAGE|BOOKING_MANAGE|QUERY_INFO|HELP|UNKNOWN",
    "confidence": 0.0-1.0,
    "reasoning": "เหตุผลที่เลือก Intent นี้"
}}
"""

# Content extraction prompt
CONTENT_EXTRACTION_PROMPT = """จากข้อความ: "{message}"

และ Intent ที่ระบุ: {intent}

ดึงข้อมูลที่จำเป็นออกมา:
1. Target (สิ่งที่ต้องการแก้ไข)
2. Action (การกระทำ)
3. New Value (ค่าใหม่ ถ้ามี)
4. Original Value (ค่าเดิม ถ้าทราบ)
5. Additional params (พารามิเตอร์เพิ่มเติม)

ตอบเป็น JSON:
{{
    "target": "...",
    "action": "...",
    "new_value": "...",
    "original_value": "...",
    "params": {{}}
}}
"""

# Safety check prompt
SAFETY_CHECK_PROMPT = """ตรวจสอบความปลอดภัยของคำสั่งนี้:

Intent: {intent}
Action: {action}
Website Type: {website_type}

กฎความปลอดภัย:
1. Mass deletion = ห้าม (dangerous)
2. ราคาต่ำกว่าต้นทุน = ต้องเตือน
3. Admin credential changes = ห้าม
4. การกระทำที่อาจทำให้เว็บล่ม = ต้อง confirm

ตอบเป็น JSON:
{{
    "passed": true/false,
    "warnings": ["..."],
    "block_reason": "..." (ถ้าถูก block)
}}
"""

# Preview generation prompt  
PREVIEW_GENERATION_PROMPT = """สร้าง Preview สำหรับการแก้ไขต่อไปนี้:

Target: {target}
Action: {action}
Original Value: {original_value}
New Value: {new_value}
Website Type: {website_type}

แสดง Diff ในรูปแบบที่เข้าใจง่ายสำหรับผู้ใช้ LINE
ใช้ emoji และ format ที่อ่านง่าย

ตัวอย่าง:
📝 แก้ไขหัวข้อ
ก่อน: "บริการของเรา"
หลัง: "บริการลูกค้าของเรา"

ตอบเป็นข้อความที่จะส่งให้ผู้ใช้ผ่าน LINE
"""

# Confirmation prompt
CONFIRMATION_PROMPT = """คำสั่งที่รอการยืนยัน:

{message}

กด ✅ เพื่อยืนยัน
กด ❌ เพื่อยกเลิก
กด 📝 เพื่อแก้ไข
"""