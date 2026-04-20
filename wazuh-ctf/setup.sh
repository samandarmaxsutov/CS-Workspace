#!/bin/bash
set -e
cd "$(dirname "$0")"

GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'

echo -e "${GREEN}"
echo "  ██╗    ██╗ █████╗ ███████╗██╗   ██╗██╗  ██╗     ██████╗████████╗███████╗"
echo "  ██║    ██║██╔══██╗╚══███╔╝██║   ██║██║  ██║    ██╔════╝╚══██╔══╝██╔════╝"
echo "  ██║ █╗ ██║███████║  ███╔╝ ██║   ██║███████║    ██║        ██║   █████╗  "
echo "  ██║███╗██║██╔══██║ ███╔╝  ██║   ██║██╔══██║    ██║        ██║   ██╔══╝  "
echo "  ╚███╔███╔╝██║  ██║███████╗╚██████╔╝██║  ██║    ╚██████╗   ██║   ██║     "
echo "   ╚══╝╚══╝ ╚═╝  ╚═╝╚══════╝ ╚═════╝ ╚═╝  ╚═╝     ╚═════╝   ╚═╝   ╚═╝   "
echo -e "${NC}"
echo -e "  ${YELLOW}TryHackMe-style Wazuh Lab Platform${NC}"
echo ""

# ── Resolve python3 ────────────────────────────────────────────────────
PY=$(command -v python3 || command -v python)
[ -z "$PY" ] && { echo -e "${RED}[!] Python 3 not found. Install: sudo apt install python3 python3-pip python3-venv${NC}"; exit 1; }
echo -e "${GREEN}[+] Python: $($PY --version)${NC}"

# ── Check Docker ────────────────────────────────────────────────────────
if ! command -v docker &>/dev/null; then
    echo -e "${RED}[!] Docker not found. Install it with:${NC}"
    echo ""
    echo "    curl -fsSL https://get.docker.com | sudo sh"
    echo "    sudo usermod -aG docker \$USER"
    echo "    newgrp docker          # apply group without re-login"
    echo ""
    echo "    Then re-run: ./setup.sh"
    echo ""
    echo -e "${YELLOW}[*] Continuing with Python setup only (no Docker steps)...${NC}"
    SKIP_DOCKER=1
fi

if [ -z "$SKIP_DOCKER" ]; then
    docker compose version &>/dev/null 2>&1 && COMPOSE="docker compose" || \
        { command -v docker-compose &>/dev/null && COMPOSE="docker-compose"; } || \
        { echo -e "${RED}[!] Docker Compose plugin not found${NC}"; exit 1; }
    echo -e "${GREEN}[+] Docker and Compose found${NC}"

    # ── Step 1: SSL certs (OpenSSL — no extra Docker image needed) ──────
    WAZUH_LAB="../wazuh-lab"
    sudo sysctl -w vm.max_map_count=262144 &>/dev/null || \
        echo -e "${YELLOW}[!] Could not set vm.max_map_count (need sudo). Run manually:${NC} sudo sysctl -w vm.max_map_count=262144"
    if [ ! -f "${WAZUH_LAB}/certs/root-ca.pem" ]; then
        echo -e "${YELLOW}[*] Generating Wazuh SSL certificates with OpenSSL...${NC}"
        bash "${WAZUH_LAB}/generate-certs.sh"
        echo -e "${GREEN}[+] Certificates generated${NC}"
    else
        echo -e "${GREEN}[+] Certificates already exist${NC}"
    fi

    # ── Step 2: Build Ubuntu agent image ────────────────────────────────
    echo -e "${YELLOW}[*] Building Ubuntu agent Docker image...${NC}"
    docker build -t wazuh-lab-ubuntu-agent "${WAZUH_LAB}/ubuntu-agent/"
    echo -e "${GREEN}[+] Ubuntu agent image built${NC}"
fi

# ── Step 3: Set up .env ─────────────────────────────────────────────────
WAZUH_LAB="${WAZUH_LAB:-../wazuh-lab}"
if [ ! -f .env ]; then
    cp .env.example .env
    CERTS_ABS=$(realpath "${WAZUH_LAB}/certs" 2>/dev/null || echo "/home/$USER/Documents/wazuh-lab/certs")
    CONF_ABS=$(realpath "${WAZUH_LAB}/config" 2>/dev/null || echo "/home/$USER/Documents/wazuh-lab/config")
    sed -i "s|WAZUH_CERTS_HOST_PATH=.*|WAZUH_CERTS_HOST_PATH=${CERTS_ABS}|" .env
    sed -i "s|WAZUH_CONFIGS_HOST_PATH=.*|WAZUH_CONFIGS_HOST_PATH=${CONF_ABS}|" .env
    echo -e "${GREEN}[+] .env created (edit WAZUH_CERTS_HOST_PATH if needed)${NC}"
fi

# ── Step 4: Python venv + deps + migrations ─────────────────────────────
if [ "${1}" != "--docker" ]; then
    # Create venv if needed
    if [ ! -d .venv ]; then
        echo -e "${YELLOW}[*] Creating Python virtual environment...${NC}"
        $PY -m venv .venv
    fi
    # Activate venv
    # shellcheck disable=SC1091
    source .venv/bin/activate
    echo -e "${YELLOW}[*] Installing Python dependencies...${NC}"
    pip install -q --upgrade pip
    pip install -q -r requirements.txt
    echo -e "${YELLOW}[*] Running migrations and seeding CTF data...${NC}"
    python manage.py makemigrations rooms lab_sessions
    python manage.py migrate
    python manage.py seed_wazuh_room
    python manage.py seed_owasp_room
    echo ""
    echo -e "${GREEN}╔══════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║     Wazuh CTF Platform Ready!                   ║${NC}"
    echo -e "${GREEN}╠══════════════════════════════════════════════════╣${NC}"
    echo -e "${GREEN}║  Platform:  http://localhost:8000                ║${NC}"
    echo -e "${GREEN}║  Admin:     http://localhost:8000/admin/         ║${NC}"
    echo -e "${GREEN}║                                                  ║${NC}"
    echo -e "${GREEN}║  Next steps:                                     ║${NC}"
    echo -e "${GREEN}║    source .venv/bin/activate                     ║${NC}"
    echo -e "${GREEN}║    python manage.py createsuperuser              ║${NC}"
    echo -e "${GREEN}║    python manage.py runserver                    ║${NC}"
    echo -e "${GREEN}╚══════════════════════════════════════════════════╝${NC}"
else
    echo -e "${YELLOW}[*] Starting platform via Docker Compose...${NC}"
    ${COMPOSE} up -d
    echo ""
    echo -e "${GREEN}╔══════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║     Wazuh CTF Platform Ready!               ║${NC}"
    echo -e "${GREEN}╠══════════════════════════════════════════════╣${NC}"
    echo -e "${GREEN}║  Platform:   http://localhost:8000           ║${NC}"
    echo -e "${GREEN}╚══════════════════════════════════════════════╝${NC}"
fi
