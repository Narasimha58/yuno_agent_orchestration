#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# Yuno AI Platform — One-command setup
# Usage: ./setup.sh
# ─────────────────────────────────────────────────────────────────────────────
set -e

BOLD='\033[1m'
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo ""
echo -e "${BOLD}${CYAN}  ⚡ Yuno AI Platform — Setup${NC}"
echo -e "${CYAN}  ─────────────────────────────────${NC}"
echo ""

# ── Check prerequisites ────────────────────────────────────────────────────
command -v python3 >/dev/null 2>&1 || { echo "❌ Python 3.10+ required"; exit 1; }
command -v node >/dev/null 2>&1 || { echo "❌ Node.js 18+ required"; exit 1; }
command -v pip >/dev/null 2>&1 || { echo "❌ pip required"; exit 1; }

echo -e "${GREEN}✓${NC} Python: $(python3 --version)"
echo -e "${GREEN}✓${NC} Node: $(node --version)"
echo ""

# ── Backend setup ──────────────────────────────────────────────────────────
echo -e "${BOLD}Setting up backend...${NC}"
cd backend

if [ ! -d "venv" ]; then
  python3 -m venv venv
  echo -e "${GREEN}✓${NC} Virtual environment created"
fi

source venv/bin/activate
pip install -r requirements.txt -q
echo -e "${GREEN}✓${NC} Python dependencies installed"

# Copy .env if not exists
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo -e "${YELLOW}⚠${NC}  Created .env from template"
  echo -e "${YELLOW}   → Edit backend/.env and add your GROQ_API_KEY${NC}"
fi

cd ..

# ── Frontend setup ─────────────────────────────────────────────────────────
echo ""
echo -e "${BOLD}Setting up frontend...${NC}"
cd frontend
npm install --silent
echo -e "${GREEN}✓${NC} Node dependencies installed"
cd ..

echo ""
echo -e "${BOLD}${GREEN}✅ Setup complete!${NC}"
echo ""
echo -e "${BOLD}Next steps:${NC}"
echo -e "  1. Edit ${CYAN}backend/.env${NC} — set your ${BOLD}GROQ_API_KEY${NC}"
echo -e "     Get one free at: https://console.groq.com/"
echo -e ""
echo -e "  2. (Optional) Add ${BOLD}TELEGRAM_BOT_TOKEN${NC} for Telegram integration"
echo -e "     Create a bot at @BotFather on Telegram"
echo -e ""
echo -e "  3. Start the platform:"
echo -e "     ${CYAN}./start.sh${NC}"
echo ""
