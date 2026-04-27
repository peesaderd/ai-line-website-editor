#!/bin/bash
# AI LINE Website Editor - Setup Script

set -e

echo "🚀 AI LINE Website Editor - Setup"
echo "=================================="

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Check Docker
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker is not installed${NC}"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}❌ Docker Compose is not installed${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Docker found${NC}"

# Create .env file if not exists
if [ ! -f .env ]; then
    echo -e "${YELLOW}📝 Creating .env file from template...${NC}"
    cp .env.example .env
    echo -e "${YELLOW}⚠️ Please edit .env file with your LINE credentials${NC}"
fi

# Create necessary directories
echo -e "${GREEN}✓ Creating directories...${NC}"
mkdir -p data logs

# Pull Ollama model
echo -e "${YELLOW}📥 Pulling Ollama model (llama3.1:70b)...${NC}"
echo -e "${YELLOW}   This may take several minutes depending on your internet${NC}"
docker run --rm -v ollama-data:/root/.ollama ollama/ollama pull llama3.1:70b || true

# Build and start containers
echo -e "${GREEN}🔨 Building Docker containers...${NC}"
docker-compose build

# Start services
echo -e "${GREEN}🚀 Starting services...${NC}"
docker-compose up -d

# Wait for services
echo -e "${YELLOW}⏳ Waiting for services to be ready...${NC}"
sleep 10

# Check health
echo -e "${GREEN}✅ Checking services...${NC}"

# API Health
if curl -sf http://localhost:8000/health > /dev/null 2>&1; then
    echo -e "${GREEN}✓ API is running${NC}"
else
    echo -e "${RED}✗ API is not responding${NC}"
fi

# Ollama Health
if curl -sf http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Ollama is running${NC}"
else
    echo -e "${YELLOW}⚠️ Ollama is starting (may take a minute)${NC}"
fi

echo ""
echo "=================================="
echo -e "${GREEN}✅ Setup Complete!${NC}"
echo "=================================="
echo ""
echo "Next steps:"
echo "1. Edit .env file with your LINE credentials"
echo "2. Set up LINE Webhook to: https://your-domain.com/webhook/line"
echo "3. Access API docs at: http://localhost:8000/docs"
echo ""
echo "Commands:"
echo "  docker-compose logs -f     # View logs"
echo "  docker-compose ps          # Check status"
echo "  docker-compose down        # Stop services"
echo "  docker-compose restart     # Restart services"