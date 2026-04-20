#!/bin/bash
# Generate Wazuh SSL certificates using OpenSSL.
# The DNs must match exactly what opensearch.yml declares in admin_dn / nodes_dn.
set -euo pipefail

CERTS_DIR="$(dirname "$0")/certs"
mkdir -p "$CERTS_DIR"
cd "$CERTS_DIR"

DAYS=3650
OU="Wazuh"; O="Wazuh"; L="California"; C="US"

echo "[certs] Generating Root CA..."
openssl genrsa -out root-ca.key 4096 2>/dev/null
openssl req -new -x509 -days $DAYS \
    -key root-ca.key -out root-ca.pem \
    -subj "/C=${C}/L=${L}/O=${O}/OU=${OU}/CN=Root CA" 2>/dev/null

sign() {
    local name="$1" cn="$2" san="${3:-}"
    echo "[certs] Signing ${name} (CN=${cn})..."
    openssl genrsa -out "${name}-key.pem" 2048 2>/dev/null
    openssl req -new -key "${name}-key.pem" -out "${name}.csr" \
        -subj "/C=${C}/L=${L}/O=${O}/OU=${OU}/CN=${cn}" 2>/dev/null

    if [ -n "$san" ]; then
        openssl x509 -req -days $DAYS \
            -in "${name}.csr" \
            -CA root-ca.pem -CAkey root-ca.key -CAcreateserial \
            -out "${name}.pem" \
            -extfile <(printf "subjectAltName=DNS:%s,IP:127.0.0.1" "$san") 2>/dev/null
    else
        openssl x509 -req -days $DAYS \
            -in "${name}.csr" \
            -CA root-ca.pem -CAkey root-ca.key -CAcreateserial \
            -out "${name}.pem" 2>/dev/null
    fi
    rm -f "${name}.csr"
}

sign "admin"            "admin"           ""
sign "wazuh.indexer"    "wazuh.indexer"   "wazuh.indexer"
sign "wazuh.manager"    "wazuh.manager"   "wazuh.manager"
sign "wazuh.dashboard"  "wazuh.dashboard" "wazuh.dashboard"

# Remove CA private key (not needed at runtime)
rm -f root-ca.key root-ca.srl

chmod -R 755 "$CERTS_DIR"

echo ""
echo "[certs] Done — certificates in ${CERTS_DIR}:"
ls -1 "$CERTS_DIR"
