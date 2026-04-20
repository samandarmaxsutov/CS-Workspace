#!/bin/bash
set -e

MANAGER="${WAZUH_MANAGER:-wazuh.manager}"
AGENT_NAME="${WAZUH_AGENT_NAME:-ubuntu-lab-agent}"

echo "[*] Wazuh Agent starting..."
echo "[*] Manager: ${MANAGER} | Agent name: ${AGENT_NAME}"

# ── Configure manager address ─────────────────────────────────────────────
sed -i "s|<address>.*</address>|<address>${MANAGER}</address>|g" /var/ossec/etc/ossec.conf

# ── FIM tuning for lab UX ─────────────────────────────────────────────────
# Default frequency is 12h and /etc is polling-only — CTF learners would
# never see the attack simulation's artefacts within a lab session.
# Enable realtime inotify on the three high-risk system dirs and drop the
# scheduled scan to 5 min as a fallback.
sed -i 's|<frequency>43200</frequency>|<frequency>300</frequency>|' /var/ossec/etc/ossec.conf
sed -i 's|<directories>/etc,/usr/bin,/usr/sbin</directories>|<directories realtime="yes">/etc,/usr/bin,/usr/sbin</directories>|' /var/ossec/etc/ossec.conf

# ── Wait for manager enrollment port ─────────────────────────────────────
echo "[*] Waiting for manager enrollment port ${MANAGER}:1515..."
until nc -z -w3 "${MANAGER}" 1515 2>/dev/null; do
    echo "[*] Not ready, retrying in 5s..."
    sleep 5
done
echo "[*] Manager is reachable."

# ── Register agent ────────────────────────────────────────────────────────
if [ ! -s /var/ossec/etc/client.keys ]; then
    echo "[*] Registering agent..."
    /var/ossec/bin/agent-auth -m "${MANAGER}" -A "${AGENT_NAME}" -P "" 2>&1 || \
        echo "[!] agent-auth failed — will rely on auto-enrollment"
else
    echo "[*] Agent already registered."
fi

# ── Start SSH ─────────────────────────────────────────────────────────────
echo "[*] Starting SSH..."
/usr/sbin/sshd

# ── Start Wazuh agent ─────────────────────────────────────────────────────
echo "[*] Starting Wazuh agent..."
/var/ossec/bin/wazuh-control start

# ── Wait for agent to connect then run attack simulation ─────────────────
echo "[*] Waiting 30s for agent to fully connect before seeding events..."
sleep 30

echo "[*] Running CTF attack simulation..."
/usr/local/bin/attack_sim.sh &

echo "[*] Agent running. Tailing logs..."
tail -F /var/ossec/logs/ossec.log
