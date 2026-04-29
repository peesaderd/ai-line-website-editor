#!/bin/bash
# ============================================
# AI LINE Website Editor - GitHub Setup Script
# Run this on your local computer
# ============================================

echo "🚀 AI LINE Website Editor - GitHub Setup"
echo "=========================================="
echo ""

# Check if git is installed
if ! command -v git &> /dev/null; then
    echo "❌ Git is not installed"
    echo "   Install from: https://git-scm.com/downloads"
    exit 1
fi

# Get GitHub username
read -p "Enter your GitHub username: " GH_USERNAME
GH_USERNAME=${GH_USERNAME:-peesaderd}

# Clone repository
echo ""
echo "📥 Cloning repository..."
git clone https://github.com/peesaderd/ai-line-website-editor.git || echo "Repo already exists, pulling latest..."

cd ai-line-website-editor || exit

echo ""
echo "✅ Repository cloned!"
echo ""
echo "📋 Next steps:"
echo "1. ตั้งค่า LINE Developer Account"
echo "2. แก้ไขไฟล์ .env ด้วย LINE credentials"
echo "3. รัน docker-compose up -d"
echo ""
echo "📚 Documentation: https://github.com/peesaderd/ai-line-website-editor"
echo ""
echo "🔗 Direct Download:"
echo "   https://github.com/peesaderd/ai-line-website-editor/archive/refs/heads/main.zip"