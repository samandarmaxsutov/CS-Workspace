FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive
ENV WAZUH_VERSION=4.14.4

# Base deps
RUN apt-get update && apt-get install -y \
    curl wget gnupg apt-transport-https lsb-release \
    ca-certificates procps supervisor netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

# Wazuh apt repo
RUN curl -s https://packages.wazuh.com/key/GPG-KEY-WAZUH \
    | gpg --no-default-keyring \
          --keyring gnupg-ring:/usr/share/keyrings/wazuh.gpg --import \
    && chmod 644 /usr/share/keyrings/wazuh.gpg \
    && echo "deb [signed-by=/usr/share/keyrings/wazuh.gpg] \
https://packages.wazuh.com/4.x/apt/ stable main" \
    > /etc/apt/sources.list.d/wazuh.list

# Install all three Wazuh components
RUN apt-get update && apt-get install -y \
    wazuh-indexer \
    wazuh-manager \
    wazuh-dashboard \
    && rm -rf /var/lib/apt/lists/*

# Filebeat OSS 7.12.1 — the Wazuh-recommended version.
# Filebeat 8.x aggressively probes /_license (Elasticsearch-only endpoint) and
# refuses to ship to OpenSearch.  The OSS 7.12.1 build has no such check and
# ships freely to Wazuh Indexer.
RUN curl -sLo /tmp/filebeat.deb \
      https://artifacts.elastic.co/downloads/beats/filebeat/filebeat-oss-7.12.1-amd64.deb \
    && dpkg -i /tmp/filebeat.deb \
    && rm /tmp/filebeat.deb

# Wazuh filebeat config + index template + module (standard Wazuh install steps)
RUN curl -so /etc/filebeat/filebeat.yml \
      https://packages.wazuh.com/4.14/tpl/wazuh/filebeat/filebeat.yml \
    && curl -so /etc/filebeat/wazuh-template.json \
      https://raw.githubusercontent.com/wazuh/wazuh/v4.14.4/extensions/elasticsearch/7.x/wazuh-template.json \
    && curl -s https://packages.wazuh.com/4.x/filebeat/wazuh-filebeat-0.4.tar.gz \
      | tar -xz -C /usr/share/filebeat/module \
    && chmod 640 /etc/filebeat/filebeat.yml /etc/filebeat/wazuh-template.json

# supervisord config
COPY supervisord.conf /etc/supervisor/conf.d/wazuh.conf

# entrypoint that wires certs + starts everything
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Dashboard on 443, agent on 1514, Wazuh API on 55000
EXPOSE 443 1514 55000

ENTRYPOINT ["/entrypoint.sh"]
