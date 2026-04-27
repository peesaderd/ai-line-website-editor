# AI LINE Website Editor

🔐 **Privacy-First | Self-hosted AI Agent for LINE-based Website Content Editing**

ระบบ AI Agent ที่รับคำสั่งจาก LINE แล้วแก้ไข Content บน Website ได้ทุกประเภท โดยข้อมูลไม่ออกนอก Server ของคุณ

[English](README.en.md) | [简体中文](README.zh.md)

---

## ✨ Features

- 🔒 **Privacy-First**: Self-hosted AI (Ollama + Llama 3) - Data ไม่ออกนอก Server
- 🌐 **Multi-CMS Support**: WordPress, Shopify, Static Sites, Custom APIs
- ⚙️ **Flexible Workflows**: Auto, Confirm, Review, Multi-Approver modes
- 💬 **LINE Integration**: รับคำสั่งเป็นภาษาไทยผ่าน LINE
- 📝 **Content Support**: Text, Price, Products, Images, Booking, etc.
- 🔄 **Rollback**: ย้อนกลับได้ทุกการเปลี่ยนแปลง
- 📊 **Audit Log**: บันทึกทุกการกระทำ

---

## 🏗️ Architecture

```
┌──────────────┐    LINE Messaging API    ┌──────────────────┐
│   LINE App   │ ─────────────────────────▶│   LINE Gateway   │
└──────────────┘                           └────────┬─────────┘
                                                     │
                                                     ▼
┌─────────────────────────────────────────────────────────────────┐
│                        🤖 AI Agent (Self-hosted)                │
│  • Intent Classification    • Safety Filter    • Content Parser│
│  • LLM: Llama 3.1 / Mistral (via Ollama)                       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ⚙️ Workflow Engine                             │
│  AUTO ─── CONFIRM ─── REVIEW ─── MULTI-APPROVER                  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│               🌐 Universal Connector Layer                       │
│  WordPress ─── Shopify ─── Static Site ─── Custom API           │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │ Customer Website │
                    └──────────────────┘
```

---

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- LINE Developer Account
- (Optional) GPU for faster AI inference

### 1. Clone & Setup

```bash
git clone <repository-url>
cd ai-line-website-editor

# Copy environment file
cp .env.example .env

# Edit .env with your LINE credentials
nano .env
```

### 2. Start Services

```bash
# Run setup script
chmod +x scripts/setup.sh
./scripts/setup.sh

# Or manually:
docker-compose up -d
```

### 3. Configure LINE Bot

1. ไปที่ [LINE Developers Console](https://developers.line.me/)
2. สร้าง Messaging API Channel
3. ตั้งค่า Webhook URL: `https://your-domain.com/webhook/line`
4. เอา Channel Secret และ Channel Token ไปใส่ใน .env

### 4. Access

- API Docs: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

---

## 📖 Usage

### LINE Commands

```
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

🔍 **ค้นหาข้อมูล**
"ดูรายการสินค้า"
"เช็คสถานะ order"

⚙️ **Settings**
/help - แสดงความช่วยเหลือ
/workflow [mode] - ตั้งค่าโหมด
```

### Workflow Modes

| Mode | Description | Use Case |
|------|-------------|----------|
| 🔴 **AUTO** | ดำเนินการทันที | งานซ้ำๆ ที่มั่นใจ |
| 🟡 **CONFIRM** | ยืนยันก่อน | แนะนำสำหรับทั่วไป |
| 🟢 **REVIEW** | ตรวจสอบก่อน | องค์กรที่มี QA |
| 🔵 **MULTI** | หลายคนอนุมัติ | งานสำคัญ |

---

## 🔌 Supported CMS

| CMS | Status | Capabilities |
|-----|--------|--------------|
| WordPress | ✅ Ready | Posts, Pages, Media, WooCommerce |
| Shopify | 🔜 Soon | Products, Collections, Pages |
| Static Sites | 🔜 Soon | Git-based editing |
| Custom API | 🔜 Soon | Any REST API |

---

## 🛡️ Security

- ✅ LINE Signature Verification
- ✅ Encrypted Credentials Storage
- ✅ Role-based Access Control
- ✅ Audit Logging
- ✅ Snapshot & Rollback
- ✅ Rate Limiting
- ✅ Self-hosted AI (No data leaves your server)

---

## 📁 Project Structure

```
ai-line-website-editor/
├── src/
│   ├── api/                    # FastAPI routes
│   ├── bot/                    # LINE Bot gateway
│   ├── agent/                  # AI Agent components
│   │   ├── llm/               # Ollama client
│   │   ├── intent/            # Intent classifier
│   │   └── safety/            # Safety filter
│   ├── workflow/              # Workflow engine
│   ├── connectors/            # CMS connectors
│   └── models/               # Database models
├── tests/                     # Unit tests
├── scripts/                   # Setup scripts
├── docker-compose.yml         # Docker orchestration
└── main.py                    # FastAPI app
```

---

## 💰 Cost Estimation

### Self-Hosted (Monthly)

| Component | Cost |
|-----------|------|
| VPS 32GB RAM, 8 vCPU | $50-100 |
| GPU (optional) | $200-500 |
| Database | $20-50 |
| **Total** | **$70-650/month** |

---

## 🤝 Contributing

1. Fork repository
2. Create feature branch
3. Make changes
4. Submit PR

---

## 📄 License

MIT License

---

## 📞 Support

- 📖 Documentation: `/docs`
- 🐛 Issues: GitHub Issues
- 💬 Discussions: GitHub Discussions