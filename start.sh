#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# Yuno AI Platform — Start
# Launches backend (FastAPI) and frontend (Vite) concurrently
# ─────────────────────────────────────────────────────────────────────────────
set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
NC='\033[0m'
BOLD='\033[1m'

echo ""
echo -e "${BOLD}${CYAN}  ⚡ Starting Yuno AI Platform${NC}"
echo ""

# Validate env
if [ ! -f "backend/.env" ]; then
  echo "❌ backend/.env not found. Run ./setup.sh first."
  exit 1
fi

GROQ_KEY=$(grep GROQ_API_KEY backend/.env | cut -d= -f2 | tr -d '[:space:]')
if [[ -z "$GROQ_KEY" || "$GROQ_KEY" == "gsk_YOUR_GROQ_API_KEY_HERE" ]]; then
  echo "❌ GROQ_API_KEY not set in backend/.env"
  echo "   Get one free at https://console.groq.com/"
  exit 1
fi

echo -e "${GREEN}✓${NC} GROQ_API_KEY found"

cleanup() {
  echo ""
  echo "Shutting down..."
  kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
  exit 0
}
trap cleanup INT TERM

# ── Start backend ──────────────────────────────────────────────────────────
echo -e "${CYAN}→${NC} Starting backend on http://localhost:8000"
cd backend
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
cd ..

sleep 2

# ── Start frontend ─────────────────────────────────────────────────────────
echo -e "${CYAN}→${NC} Starting frontend on http://localhost:3000"
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo -e "${BOLD}${GREEN}🚀 Platform running!${NC}"
echo -e "   UI:      ${CYAN}http://localhost:3000${NC}"
echo -e "   API:     ${CYAN}http://localhost:8000${NC}"
echo -e "   API Docs:${CYAN}http://localhost:8000/docs${NC}"
echo ""
echo -e "Press Ctrl+C to stop."
echo ""

wait
