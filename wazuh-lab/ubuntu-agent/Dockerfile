FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    curl \
    gnupg \
    apt-transport-https \
    lsb-release \
    netcat-openbsd \
    net-tools \
    iproute2 \
    iputils-ping \
    dnsutils \
    tcpdump \
    less \
    procps \
    sudo \
    vim \
    nano \
    wget \
    htop \
    python3 \
    openssh-server \
    && rm -rf /var/lib/apt/lists/*

# Add Wazuh repository
RUN curl -s https://packages.wazuh.com/key/GPG-KEY-WAZUH \
    | gpg --no-default-keyring --keyring gnupg-ring:/usr/share/keyrings/wazuh.gpg --import \
    && chmod 644 /usr/share/keyrings/wazuh.gpg \
    && echo "deb [signed-by=/usr/share/keyrings/wazuh.gpg] https://packages.wazuh.com/4.x/apt/ stable main" \
    | tee /etc/apt/sources.list.d/wazuh.list

# Install Wazuh agent
RUN apt-get update && \
    WAZUH_MANAGER="placeholder" apt-get install -y wazuh-agent && \
    rm -rf /var/lib/apt/lists/*

# Configure SSH
RUN mkdir /var/run/sshd && \
    echo 'root:WazuhLab!' | chpasswd && \
    sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin yes/' /etc/ssh/sshd_config && \
    sed -i 's/#PasswordAuthentication yes/PasswordAuthentication yes/' /etc/ssh/sshd_config

# Create lab user for attack scenarios
RUN useradd -m -s /bin/bash labuser && \
    echo 'labuser:labpass' | chpasswd && \
    usermod -aG sudo labuser

# Ensure log directories exist
RUN mkdir -p /var/log/apache2

# Copy scripts
COPY entrypoint.sh /entrypoint.sh
COPY attack_sim.sh /usr/local/bin/attack_sim.sh
RUN chmod +x /entrypoint.sh /usr/local/bin/attack_sim.sh

EXPOSE 22

CMD ["/entrypoint.sh"]
