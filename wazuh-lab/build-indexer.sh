#!/usr/bin/env bash
# Builds a pre-initialized wazuh-indexer image with security already set up.
# Result: ~60s saved per lab startup (no securityadmin.sh wait).
set -e

WAZUH_VER="4.14.4"
IMAGE_NAME="wazuh-lab-indexer:${WAZUH_VER}"
CERTS="$(dirname "$0")/certs"
CONFIGS="$(dirname "$0")/config"

echo "==> Starting temporary indexer to initialize security..."
docker rm -f wazuh_init_tmp 2>/dev/null || true
docker volume rm wazuh_init_data 2>/dev/null || true

docker run -d --name wazuh_init_tmp \
  -e "OPENSEARCH_JAVA_OPTS=-Xms512m -Xmx512m" \
  --ulimit memlock=-1:-1 --ulimit nofile=65536:65536 \
  -v "wazuh_init_data:/var/lib/wazuh-indexer" \
  -v "$CERTS/root-ca.pem:/usr/share/wazuh-indexer/config/certs/root-ca.pem:ro" \
  -v "$CERTS/wazuh.indexer.pem:/usr/share/wazuh-indexer/config/certs/wazuh.indexer.pem:ro" \
  -v "$CERTS/wazuh.indexer-key.pem:/usr/share/wazuh-indexer/config/certs/wazuh.indexer-key.pem:ro" \
  -v "$CERTS/admin.pem:/usr/share/wazuh-indexer/config/certs/admin.pem:ro" \
  -v "$CERTS/admin-key.pem:/usr/share/wazuh-indexer/config/certs/admin-key.pem:ro" \
  -v "$CONFIGS/wazuh-indexer/opensearch.yml:/usr/share/wazuh-indexer/config/opensearch.yml:ro" \
  "wazuh/wazuh-indexer:${WAZUH_VER}"

echo "==> Waiting for indexer port 9200..."
until docker exec wazuh_init_tmp curl -sk --max-time 3 https://127.0.0.1:9200/ \
    -o /dev/null 2>/dev/null; do
  sleep 5
done
echo "    -> Indexer up"

echo "==> Running securityadmin.sh..."
docker exec -e JAVA_HOME=/usr/share/wazuh-indexer/jdk wazuh_init_tmp \
  bash /usr/share/wazuh-indexer/plugins/opensearch-security/tools/securityadmin.sh \
    -cd /usr/share/wazuh-indexer/config/opensearch-security/ \
    -nhnv \
    -cacert /usr/share/wazuh-indexer/config/certs/root-ca.pem \
    -cert   /usr/share/wazuh-indexer/config/certs/admin.pem \
    -key    /usr/share/wazuh-indexer/config/certs/admin-key.pem \
    -p 9200 -icl | tail -5

echo "==> Stopping indexer gracefully..."
docker stop wazuh_init_tmp

echo "==> Committing pre-initialized image..."
docker commit \
  --change='CMD ["opensearchwrapper"]' \
  --message "Pre-initialized security index (no securityadmin.sh needed)" \
  wazuh_init_tmp "$IMAGE_NAME"

echo "==> Cleanup..."
docker rm wazuh_init_tmp
docker volume rm wazuh_init_data

echo ""
echo "Done! Image: $IMAGE_NAME"
echo "Use this image instead of wazuh/wazuh-indexer:${WAZUH_VER} in docker_manager.py"
echo "Expected startup time: ~2-3 min (was 4-5 min)"
