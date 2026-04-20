#!/usr/bin/env bash
set -e

CERTS_DIR="/run/certs"        # certs mounted here (ro)
FLAG="/var/lib/wazuh-indexer/.security_initialized"

# ── 1. Copy certs to expected locations ──────────────────────────────────────
copy_certs() {
    # Indexer
    install -d /etc/wazuh-indexer/certs
    cp "$CERTS_DIR/root-ca.pem"           /etc/wazuh-indexer/certs/
    cp "$CERTS_DIR/wazuh.indexer.pem"     /etc/wazuh-indexer/certs/
    cp "$CERTS_DIR/wazuh.indexer-key.pem" /etc/wazuh-indexer/certs/
    cp "$CERTS_DIR/admin.pem"             /etc/wazuh-indexer/certs/
    cp "$CERTS_DIR/admin-key.pem"         /etc/wazuh-indexer/certs/
    chown -R wazuh-indexer:wazuh-indexer /etc/wazuh-indexer/certs
    chmod 500 /etc/wazuh-indexer/certs
    chmod 400 /etc/wazuh-indexer/certs/*

    # Manager / Filebeat (filebeat.yml expects filebeat.pem / filebeat-key.pem)
    install -d /etc/filebeat/certs
    cp "$CERTS_DIR/root-ca.pem"           /etc/filebeat/certs/
    cp "$CERTS_DIR/wazuh.manager.pem"     /etc/filebeat/certs/filebeat.pem
    cp "$CERTS_DIR/wazuh.manager-key.pem" /etc/filebeat/certs/filebeat-key.pem
    chmod 400 /etc/filebeat/certs/*.pem

    # Dashboard
    install -d /etc/wazuh-dashboard/certs
    cp "$CERTS_DIR/root-ca.pem"              /etc/wazuh-dashboard/certs/
    cp "$CERTS_DIR/wazuh.dashboard.pem"      /etc/wazuh-dashboard/certs/
    cp "$CERTS_DIR/wazuh.dashboard-key.pem"  /etc/wazuh-dashboard/certs/
    chown -R wazuh-dashboard:wazuh-dashboard /etc/wazuh-dashboard/certs
}

# ── 2. Start indexer + run securityadmin (once) ───────────────────────────────
init_security() {
    if [ -f "$FLAG" ]; then
        echo "[init] Security already initialized, skipping."
        return 0
    fi

    echo "[init] Starting indexer for security initialization..."
    su -s /bin/bash wazuh-indexer -c \
        "OPENSEARCH_PATH_CONF=/etc/wazuh-indexer \
         OPENSEARCH_JAVA_OPTS='-Xms512m -Xmx512m' \
         JAVA_HOME=/usr/share/wazuh-indexer/jdk \
         /usr/share/wazuh-indexer/bin/opensearch" &
    INDEXER_PID=$!

    echo "[init] Waiting for port 9200..."
    until curl -sk --max-time 3 https://127.0.0.1:9200/ -o /dev/null 2>/dev/null; do
        sleep 4
    done
    echo "[init] Indexer up — running securityadmin.sh..."

    JAVA_HOME=/usr/share/wazuh-indexer/jdk \
    bash /usr/share/wazuh-indexer/plugins/opensearch-security/tools/securityadmin.sh \
        -cd /etc/wazuh-indexer/opensearch-security/ \
        -nhnv \
        -cacert /etc/wazuh-indexer/certs/root-ca.pem \
        -cert   /etc/wazuh-indexer/certs/admin.pem \
        -key    /etc/wazuh-indexer/certs/admin-key.pem \
        -p 9200 -icl

    echo "[init] Security initialized."
    touch "$FLAG"

    echo "[init] Stopping temporary indexer..."
    kill $INDEXER_PID
    wait $INDEXER_PID 2>/dev/null || true
    sleep 2
}

# ── 3. Apply runtime config (passwords, API URL) ─────────────────────────────
apply_env() {
    local admin_pass="${WAZUH_ADMIN_PASSWORD:-admin}"
    local api_pass="${WAZUH_API_PASSWORD:-MyS3cr37P450r.*-}"

    # Filebeat output.elasticsearch creds (template has ${username} placeholder,
    # plain "password:" line — both need absolute values).
    sed -i "s|username: *\${username}|username: \"admin\"|" \
        /etc/filebeat/filebeat.yml 2>/dev/null || true
    sed -i "s|^  password:.*|  password: \"${admin_pass}\"|" \
        /etc/filebeat/filebeat.yml 2>/dev/null || true

    # Dashboard wazuh.yml API password (both config locations).
    # The wazuh dashboard plugin actually reads from the data/ path — the /etc
    # one is only used as a reference. Pre-create the real file so the plugin
    # doesn't auto-generate it with the default wazuh-wui:wazuh-wui creds.
    sed -i "s|password:.*|password: \"${api_pass}\"|" \
        /etc/wazuh-dashboard/wazuh.yml 2>/dev/null || true

    mkdir -p /usr/share/wazuh-dashboard/data/wazuh/config
    cat > /usr/share/wazuh-dashboard/data/wazuh/config/wazuh.yml <<EOF
hosts:
  - default:
      url: https://localhost
      port: 55000
      username: wazuh-wui
      password: "${api_pass}"
      run_as: false
EOF
    # Plugin also creates sibling dirs (downloads/) at runtime — chown the
    # whole tree so the wazuh-dashboard user can write under data/wazuh/.
    chown -R wazuh-dashboard:wazuh-dashboard /usr/share/wazuh-dashboard/data/wazuh
    chmod 600 /usr/share/wazuh-dashboard/data/wazuh/config/wazuh.yml
}

# ── 4. Start manager after indexer is healthy ────────────────────────────────
start_manager_when_ready() {
    set +e  # don't exit on errors in this background job
    until curl -sk --max-time 3 -u "admin:${WAZUH_ADMIN_PASSWORD:-admin}" \
        https://127.0.0.1:9200/ -o /dev/null 2>/dev/null; do
        sleep 5
    done
    echo "[startup] Indexer healthy — loading wazuh-alerts index template..."
    # wazuh-template.json is in Elasticsearch 7.x LEGACY format; PUT it to the
    # legacy /_template/ endpoint directly. (`filebeat setup` uses composable
    # /_index_template/ which rejects this format with "unknown field [settings]".)
    curl -sk -u "admin:${WAZUH_ADMIN_PASSWORD:-admin}" -X PUT \
        -H "Content-Type: application/json" \
        -d @/etc/filebeat/wazuh-template.json \
        "https://127.0.0.1:9200/_template/wazuh" \
        >/var/log/filebeat/setup.log 2>&1 \
        && echo "[startup] wazuh template loaded." \
        || echo "[startup] template load failed (see /var/log/filebeat/setup.log)"

    echo "[startup] Starting manager & filebeat..."
    supervisorctl start wazuh-manager
    supervisorctl start filebeat || true

    until curl -sk --max-time 3 https://127.0.0.1:55000/ -o /dev/null 2>/dev/null; do
        sleep 5
    done
    echo "[startup] Manager API ready — syncing wazuh-wui password..."
    local api_pass="${WAZUH_API_PASSWORD:-MyS3cr37P450r.*-}"
    # Retry up to 30s — the API is reachable before the security DB is fully loaded
    for _ in $(seq 1 15); do
        CUR_CODE=$(curl -sk --max-time 5 -u "wazuh-wui:${api_pass}" \
            -X POST https://127.0.0.1:55000/security/user/authenticate \
            -o /dev/null -w '%{http_code}' 2>/dev/null)
        if [ "$CUR_CODE" = "200" ]; then
            echo "[startup] wazuh-wui already uses target password."
            break
        fi
        TOKEN=$(curl -sk --max-time 5 -u "wazuh-wui:wazuh-wui" \
            -X POST https://127.0.0.1:55000/security/user/authenticate 2>/dev/null \
            | python3 -c "import sys,json; print(json.load(sys.stdin)['data']['token'])" 2>/dev/null)
        if [ -n "$TOKEN" ]; then
            RESP_CODE=$(curl -sk --max-time 5 -X PUT \
                -H "Authorization: Bearer $TOKEN" \
                -H "Content-Type: application/json" \
                -d "{\"password\":\"${api_pass}\"}" \
                "https://127.0.0.1:55000/security/users/2" \
                -o /dev/null -w '%{http_code}' 2>/dev/null)
            if [ "$RESP_CODE" = "200" ]; then
                echo "[startup] wazuh-wui password updated."
                break
            fi
        fi
        sleep 2
    done

    echo "[startup] Starting dashboard..."
    supervisorctl start wazuh-dashboard
}

# ── Main ──────────────────────────────────────────────────────────────────────
mkdir -p /var/log/wazuh-indexer /var/log/filebeat /var/log/wazuh-dashboard \
         /var/log/supervisor

copy_certs
init_security
apply_env

# Start background waiter then hand off to supervisord
start_manager_when_ready &

exec /usr/bin/supervisord -c /etc/supervisor/supervisord.conf
