#!/bin/bash
set -e

WAZUH_VERSION="4.14.4"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_banner() {
    echo -e "${BLUE}"
    echo "  ██╗    ██╗ █████╗ ███████╗██╗   ██╗██╗  ██╗    ██╗      █████╗ ██████╗ "
    echo "  ██║    ██║██╔══██╗╚══███╔╝██║   ██║██║  ██║    ██║     ██╔══██╗██╔══██╗"
    echo "  ██║ █╗ ██║███████║  ███╔╝ ██║   ██║███████║    ██║     ███████║██████╔╝"
    echo "  ██║███╗██║██╔══██║ ███╔╝  ██║   ██║██╔══██║    ██║     ██╔══██║██╔══██╗"
    echo "  ╚███╔███╔╝██║  ██║███████╗╚██████╔╝██║  ██║    ███████╗██║  ██║██████╔╝"
    echo "   ╚══╝╚══╝ ╚═╝  ╚═╝╚══════╝ ╚═════╝ ╚═╝  ╚═╝    ╚══════╝╚═╝  ╚═╝╚═════╝ "
    echo -e "${NC}"
    echo -e "  ${GREEN}Docker Security Lab — Wazuh ${WAZUH_VERSION}${NC}"
    echo ""
}

check_requirements() {
    echo -e "${YELLOW}[*] Checking requirements...${NC}"

    if ! command -v docker &>/dev/null; then
        echo -e "${RED}[!] Docker not found. Install it from https://docs.docker.com/get-docker/${NC}"
        exit 1
    fi

    # Support both docker compose v2 and docker-compose v1
    if docker compose version &>/dev/null 2>&1; then
        COMPOSE_CMD="docker compose"
    elif command -v docker-compose &>/dev/null; then
        COMPOSE_CMD="docker-compose"
    else
        echo -e "${RED}[!] Docker Compose not found. Install it first.${NC}"
        exit 1
    fi

    echo -e "${GREEN}[+] Docker: $(docker --version)${NC}"
    echo -e "${GREEN}[+] Compose: ${COMPOSE_CMD}${NC}"
}

set_kernel_params() {
    echo -e "${YELLOW}[*] Setting vm.max_map_count (required for OpenSearch)...${NC}"
    if sudo sysctl -w vm.max_map_count=262144 &>/dev/null; then
        echo -e "${GREEN}[+] vm.max_map_count=262144 set.${NC}"
    else
        echo -e "${RED}[!] Could not set vm.max_map_count. Run manually:${NC}"
        echo "    sudo sysctl -w vm.max_map_count=262144"
        exit 1
    fi
    # Persist across reboots
    if ! grep -q "vm.max_map_count" /etc/sysctl.conf 2>/dev/null; then
        echo "vm.max_map_count=262144" | sudo tee -a /etc/sysctl.conf > /dev/null
    fi
}

generate_certs() {
    echo -e "${YELLOW}[*] Generating SSL certificates with OpenSSL...${NC}"
    mkdir -p certs

    if [ -f "certs/root-ca.pem" ]; then
        echo -e "${GREEN}[+] Certificates already exist, skipping generation.${NC}"
        return
    fi

    bash "$(dirname "$0")/generate-certs.sh"
    echo -e "${GREEN}[+] Certificates generated in ./certs/${NC}"
}

start_lab() {
    echo -e "${YELLOW}[*] Building Ubuntu agent image...${NC}"
    ${COMPOSE_CMD} build ubuntu-agent

    echo -e "${YELLOW}[*] Starting Wazuh lab services...${NC}"
    ${COMPOSE_CMD} up -d

    echo ""
    echo -e "${YELLOW}[*] Waiting for services to initialize (this takes 2-3 minutes)...${NC}"
    echo -e "${YELLOW}    Run '${COMPOSE_CMD} logs -f' in another terminal to watch progress.${NC}"
}

print_info() {
    echo ""
    echo -e "${GREEN}╔══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║              Wazuh Lab is Starting!                     ║${NC}"
    echo -e "${GREEN}╠══════════════════════════════════════════════════════════╣${NC}"
    echo -e "${GREEN}║                                                          ║${NC}"
    echo -e "${GREEN}║  Dashboard (Web GUI):  https://localhost                 ║${NC}"
    echo -e "${GREEN}║  Username:             admin                             ║${NC}"
    echo -e "${GREEN}║  Password:             SecretPassword1!                  ║${NC}"
    echo -e "${GREEN}║                                                          ║${NC}"
    echo -e "${GREEN}║  Wazuh API:            https://localhost:55000           ║${NC}"
    echo -e "${GREEN}║  API Username:         wazuh-wui                        ║${NC}"
    echo -e "${GREEN}║  API Password:         MyS3cr37P450r.*-                  ║${NC}"
    echo -e "${GREEN}║                                                          ║${NC}"
    echo -e "${GREEN}║  Ubuntu Agent SSH:     ssh root@localhost -p 2222        ║${NC}"
    echo -e "${GREEN}║  Root Password:        WazuhLab!                        ║${NC}"
    echo -e "${GREEN}║  Lab User:             labuser / labpass                 ║${NC}"
    echo -e "${GREEN}║                                                          ║${NC}"
    echo -e "${GREEN}║  NOTE: Dashboard may take 2-3 min to fully load         ║${NC}"
    echo -e "${GREEN}║                                                          ║${NC}"
    echo -e "${GREEN}╠══════════════════════════════════════════════════════════╣${NC}"
    echo -e "${GREEN}║  Useful commands:                                        ║${NC}"
    echo -e "${GREEN}║    View logs:   ${COMPOSE_CMD} logs -f               ║${NC}"
    echo -e "${GREEN}║    Stop lab:    ${COMPOSE_CMD} down                  ║${NC}"
    echo -e "${GREEN}║    Destroy:     ${COMPOSE_CMD} down -v               ║${NC}"
    echo -e "${GREEN}║    Agent shell: docker exec -it wazuh-ubuntu-agent bash ║${NC}"
    echo -e "${GREEN}╚══════════════════════════════════════════════════════════╝${NC}"
    echo ""
}

# ── Main ─────────────────────────────────────────────────────────────────────

cd "$(dirname "$0")"

print_banner
check_requirements
set_kernel_params
generate_certs
start_lab
print_info
