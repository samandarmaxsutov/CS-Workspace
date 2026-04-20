"""
Per-user Wazuh lab session manager using the Docker SDK.
Each session gets an isolated Docker network with its own Wazuh stack.
"""
import threading
import time
import logging

import docker
import docker.errors
import requests
import urllib3

from django.conf import settings

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
logger = logging.getLogger(__name__)

_WAZUH_VER = settings.WAZUH_VERSION
_CERTS = settings.WAZUH_CERTS_HOST_PATH
_CONFIGS = settings.WAZUH_CONFIGS_HOST_PATH
_AGENT_IMAGE = settings.WAZUH_UBUNTU_AGENT_IMAGE
_ADMIN_PASS = settings.WAZUH_ADMIN_PASSWORD
_API_PASS = settings.WAZUH_API_PASSWORD


def _client():
    try:
        return docker.from_env(timeout=300)
    except docker.errors.DockerException as exc:
        raise RuntimeError(
            "Cannot connect to Docker daemon. "
            "Is Docker installed and running? "
            "Run: curl -fsSL https://get.docker.com | sudo sh && "
            "sudo usermod -aG docker $USER && newgrp docker"
        ) from exc


# ── Port allocation ───────────────────────────────────────────────────────────

def allocate_ports() -> tuple[int, int]:
    """Return (dashboard_port, ssh_port) from the configured pools."""
    from lab_sessions.models import LabSession

    used_dash = set(
        LabSession.objects.filter(
            status__in=["starting", "running"]
        ).values_list("dashboard_port", flat=True)
    )
    used_ssh = set(
        LabSession.objects.filter(
            status__in=["starting", "running"]
        ).values_list("ssh_port", flat=True)
    )

    dash_port = next(
        (p for p in range(
            settings.WAZUH_DASHBOARD_PORT_START,
            settings.WAZUH_DASHBOARD_PORT_END + 1,
        ) if p not in used_dash),
        None,
    )
    ssh_port = next(
        (p for p in range(
            settings.WAZUH_SSH_PORT_START,
            settings.WAZUH_SSH_PORT_END + 1,
        ) if p not in used_ssh),
        None,
    )

    if dash_port is None or ssh_port is None:
        raise RuntimeError("No available ports — lab is at capacity.")

    return dash_port, ssh_port


# ── Session lifecycle ─────────────────────────────────────────────────────────

def start_session_async(session_id: str) -> None:
    """Spawn a background thread to start the Docker containers."""
    thread = threading.Thread(
        target=_start_session,
        args=(session_id,),
        daemon=True,
        name=f"wazuh-session-{str(session_id)[:8]}",
    )
    thread.start()


_ALLINONE_IMAGE = f"wazuh-lab-allinone:{settings.WAZUH_VERSION}"
_ALLINONE_CONFIGS = settings.WAZUH_CONFIGS_HOST_PATH.replace(
    "wazuh-lab/config", "wazuh-lab/wazuh-allinone/config"
)


def _allinone_available() -> bool:
    try:
        _client().images.get(_ALLINONE_IMAGE)
        return True
    except docker.errors.ImageNotFound:
        return False


def _start_session(session_id: str) -> None:
    if _allinone_available():
        _start_session_allinone(session_id)
    else:
        _start_session_multi(session_id)


# ── All-in-one (1 Wazuh container + 1 agent) ─────────────────────────────────

def _start_session_allinone(session_id: str) -> None:
    from lab_sessions.models import LabSession

    try:
        session = LabSession.objects.get(session_id=session_id)
        sid = str(session_id).replace("-", "")[:12]
        client = _client()
        network_name = f"wazuh_{sid}"

        logger.info("[allinone] Starting session %s", sid)

        def _step(msg: str) -> None:
            session.status_message = msg
            session.save(update_fields=["status_message"])
            logger.info("[%s] %s", sid, msg)

        _step("Tarmoq yaratilmoqda…")
        try:
            client.networks.get(network_name).remove()
        except docker.errors.NotFound:
            pass
        network = client.networks.create(network_name, driver="bridge")
        session.network_id = network.id
        session.save(update_fields=["network_id"])

        ulimits = [
            docker.types.Ulimit(name="memlock", soft=-1, hard=-1),
            docker.types.Ulimit(name="nofile", soft=65536, hard=65536),
        ]

        # ── Single Wazuh container ────────────────────────────────────────────
        _step("Wazuh stack ishga tushirilmoqda (indexer + manager + dashboard)…")
        allinone = client.containers.run(
            _ALLINONE_IMAGE,
            name=f"wazuh_all_{sid}",
            hostname="wazuh.manager",
            network=network_name,
            detach=True,
            ports={"443/tcp": session.dashboard_port},
            environment={
                "WAZUH_ADMIN_PASSWORD": _ADMIN_PASS,
                "WAZUH_API_PASSWORD":   _API_PASS,
            },
            ulimits=ulimits,
            volumes={
                f"wazuh_data_{sid}": {"bind": "/var/lib/wazuh-indexer", "mode": "rw"},
                f"wazuh_ossec_{sid}": {"bind": "/var/ossec", "mode": "rw"},
                f"{_CERTS}": {"bind": "/run/certs", "mode": "ro"},
                f"{_ALLINONE_CONFIGS}/opensearch.yml":
                    {"bind": "/etc/wazuh-indexer/opensearch.yml", "mode": "ro"},
                f"{_ALLINONE_CONFIGS}/opensearch_dashboards.yml":
                    {"bind": "/etc/wazuh-dashboard/opensearch_dashboards.yml", "mode": "ro"},
                f"{_ALLINONE_CONFIGS}/wazuh.yml":
                    {"bind": "/etc/wazuh-dashboard/wazuh.yml", "mode": "ro"},
            },
        )

        # ── Ubuntu Agent ──────────────────────────────────────────────────────
        agent = client.containers.run(
            _AGENT_IMAGE,
            name=f"wazuh_agent_{sid}",
            hostname="ubuntu-agent",
            network=network_name,
            detach=True,
            ports={"22/tcp": session.ssh_port},
            environment={
                "WAZUH_MANAGER": "wazuh.manager",
                "WAZUH_AGENT_NAME": f"agent-{sid[:8]}",
            },
            cap_add=["SYS_PTRACE", "NET_ADMIN", "AUDIT_WRITE"],
        )

        session.container_ids = {"allinone": allinone.id, "agent": agent.id}
        session.save(update_fields=["container_ids"])

        _wait_for_dashboard(session, sid, step_fn=_step)

    except Exception as exc:
        logger.exception("Failed to start allinone session %s: %s", session_id, exc)
        try:
            session = LabSession.objects.get(session_id=session_id)
            session.status = LabSession.STATUS_ERROR
            session.error_message = str(exc).splitlines()[0]
            session.save(update_fields=["status", "error_message"])
        except Exception:
            pass
        if "Cannot connect to Docker" not in str(exc):
            _destroy_containers(str(session_id).replace("-", "")[:12])


# ── Multi-container fallback (4 containers) ───────────────────────────────────

def _start_session_multi(session_id: str) -> None:
    from lab_sessions.models import LabSession

    try:
        session = LabSession.objects.get(session_id=session_id)
        sid = str(session_id).replace("-", "")[:12]

        client = _client()
        network_name = f"wazuh_{sid}"

        logger.info("[multi] Starting session %s (ports dash=%s ssh=%s)",
                    sid, session.dashboard_port, session.ssh_port)

        def _step(msg: str) -> None:
            session.status_message = msg
            session.save(update_fields=["status_message"])
            logger.info("[%s] %s", sid, msg)

        _step("Tarmoq yaratilmoqda…")
        try:
            client.networks.get(network_name).remove()
        except docker.errors.NotFound:
            pass
        network = client.networks.create(network_name, driver="bridge")
        session.network_id = network.id
        session.save(update_fields=["network_id"])

        common_ulimits = [
            docker.types.Ulimit(name="memlock", soft=-1, hard=-1),
            docker.types.Ulimit(name="nofile", soft=65536, hard=65536),
        ]

        _step("Indeksator konteyner ishga tushirilmoqda…")
        indexer = client.containers.run(
            f"wazuh/wazuh-indexer:{_WAZUH_VER}",
            name=f"wazuh_idx_{sid}",
            hostname="wazuh.indexer",
            network=network_name,
            detach=True,
            environment={"OPENSEARCH_JAVA_OPTS": "-Xms512m -Xmx512m"},
            ulimits=common_ulimits,
            volumes={
                f"wazuh_idx_{sid}": {"bind": "/var/lib/wazuh-indexer", "mode": "rw"},
                f"{_CERTS}/root-ca.pem": {"bind": "/usr/share/wazuh-indexer/config/certs/root-ca.pem", "mode": "ro"},
                f"{_CERTS}/wazuh.indexer.pem": {"bind": "/usr/share/wazuh-indexer/config/certs/wazuh.indexer.pem", "mode": "ro"},
                f"{_CERTS}/wazuh.indexer-key.pem": {"bind": "/usr/share/wazuh-indexer/config/certs/wazuh.indexer-key.pem", "mode": "ro"},
                f"{_CERTS}/admin.pem": {"bind": "/usr/share/wazuh-indexer/config/certs/admin.pem", "mode": "ro"},
                f"{_CERTS}/admin-key.pem": {"bind": "/usr/share/wazuh-indexer/config/certs/admin-key.pem", "mode": "ro"},
                f"{_CONFIGS}/wazuh-indexer/opensearch.yml": {"bind": "/usr/share/wazuh-indexer/config/opensearch.yml", "mode": "ro"},
            },
        )

        _step("Indeksator tayyor bo'lishini kutmoqda (1–2 daqiqa)…")
        if not _init_indexer_security(indexer, step_fn=_step):
            raise RuntimeError("OpenSearch Security initialization failed. Check indexer logs.")

        _step("Manager va Dashboard konteynerlar ishga tushirilmoqda…")
        manager = client.containers.run(
            f"wazuh/wazuh-manager:{_WAZUH_VER}",
            name=f"wazuh_mgr_{sid}",
            hostname="wazuh.manager",
            network=network_name,
            detach=True,
            ulimits=[
                docker.types.Ulimit(name="memlock", soft=-1, hard=-1),
                docker.types.Ulimit(name="nofile", soft=655360, hard=655360),
            ],
            environment={
                "INDEXER_URL": "https://wazuh.indexer:9200",
                "INDEXER_USERNAME": "admin",
                "INDEXER_PASSWORD": _ADMIN_PASS,
                "FILEBEAT_SSL_VERIFICATION_MODE": "full",
                "SSL_CERTIFICATE_AUTHORITIES": "/etc/ssl/root-ca.pem",
                "SSL_CERTIFICATE": "/etc/ssl/filebeat.pem",
                "SSL_KEY": "/etc/ssl/filebeat-key.pem",
                "API_USERNAME": "wazuh-wui",
                "API_PASSWORD": _API_PASS,
            },
            volumes={
                f"wazuh_api_{sid}": {"bind": "/var/ossec/api/configuration", "mode": "rw"},
                f"wazuh_etc_{sid}": {"bind": "/var/ossec/etc", "mode": "rw"},
                f"wazuh_logs_{sid}": {"bind": "/var/ossec/logs", "mode": "rw"},
                f"{_CERTS}/root-ca.pem": {"bind": "/etc/ssl/root-ca.pem", "mode": "ro"},
                f"{_CERTS}/wazuh.manager.pem": {"bind": "/etc/ssl/filebeat.pem", "mode": "ro"},
                f"{_CERTS}/wazuh.manager-key.pem": {"bind": "/etc/ssl/filebeat-key.pem", "mode": "ro"},
            },
        )

        dashboard = client.containers.run(
            f"wazuh/wazuh-dashboard:{_WAZUH_VER}",
            name=f"wazuh_dash_{sid}",
            hostname="wazuh.dashboard",
            network=network_name,
            detach=True,
            ports={"5601/tcp": session.dashboard_port},
            environment={
                "INDEXER_USERNAME": "admin",
                "INDEXER_PASSWORD": _ADMIN_PASS,
                "WAZUH_API_URL": "https://wazuh.manager",
                "DASHBOARD_USERNAME": "kibanaserver",
                "DASHBOARD_PASSWORD": "kibanaserver",
                "API_USERNAME": "wazuh-wui",
                "API_PASSWORD": _API_PASS,
            },
            volumes={
                f"{_CERTS}/root-ca.pem": {"bind": "/usr/share/wazuh-dashboard/certs/root-ca.pem", "mode": "ro"},
                f"{_CERTS}/wazuh.dashboard.pem": {"bind": "/usr/share/wazuh-dashboard/certs/wazuh.dashboard.pem", "mode": "ro"},
                f"{_CERTS}/wazuh.dashboard-key.pem": {"bind": "/usr/share/wazuh-dashboard/certs/wazuh.dashboard-key.pem", "mode": "ro"},
                f"{_CONFIGS}/wazuh-dashboard/opensearch_dashboards.yml": {"bind": "/usr/share/wazuh-dashboard/config/opensearch_dashboards.yml", "mode": "ro"},
                f"{_CONFIGS}/wazuh-dashboard/wazuh.yml": {"bind": "/usr/share/wazuh-dashboard/data/wazuh/config/wazuh.yml", "mode": "ro"},
            },
        )

        agent = client.containers.run(
            _AGENT_IMAGE,
            name=f"wazuh_agent_{sid}",
            hostname="ubuntu-agent",
            network=network_name,
            detach=True,
            ports={"22/tcp": session.ssh_port},
            environment={
                "WAZUH_MANAGER": "wazuh.manager",
                "WAZUH_AGENT_NAME": f"agent-{sid[:8]}",
            },
            cap_add=["SYS_PTRACE", "NET_ADMIN", "AUDIT_WRITE"],
        )

        session.container_ids = {
            "indexer": indexer.id,
            "manager": manager.id,
            "dashboard": dashboard.id,
            "agent": agent.id,
        }
        session.save(update_fields=["container_ids"])

        _wait_for_dashboard(session, sid, step_fn=_step)

    except Exception as exc:
        logger.exception("Failed to start session %s: %s", session_id, exc)
        try:
            session = LabSession.objects.get(session_id=session_id)
            session.status = LabSession.STATUS_ERROR
            session.error_message = str(exc).splitlines()[0]
            session.save(update_fields=["status", "error_message"])
        except Exception:
            pass
        if "Cannot connect to Docker" not in str(exc):
            _destroy_containers(str(session_id).replace("-", "")[:12])


def _init_indexer_security(indexer, timeout: int = 180, step_fn=None) -> bool:
    """Wait for indexer readiness then run securityadmin.sh to initialize the security index."""
    deadline = time.time() + timeout
    logger.info("Waiting for indexer port 9200...")

    while time.time() < deadline:
        try:
            result = indexer.exec_run(
                ["curl", "-sk", "--max-time", "3", "https://127.0.0.1:9200/"],
                environment={"HOME": "/tmp"},
            )
            if result.exit_code == 0 and result.output:
                break
        except Exception:
            pass
        time.sleep(5)
    else:
        logger.warning("Indexer did not respond within %ds", timeout)
        return False

    if step_fn:
        step_fn("Xavfsizlik indeksi sozlanmoqda…")
    logger.info("Indexer ready — initializing security...")
    result = indexer.exec_run(
        [
            "bash",
            "/usr/share/wazuh-indexer/plugins/opensearch-security/tools/securityadmin.sh",
            "-cd", "/usr/share/wazuh-indexer/config/opensearch-security/",
            "-nhnv",
            "-cacert", "/usr/share/wazuh-indexer/config/certs/root-ca.pem",
            "-cert",   "/usr/share/wazuh-indexer/config/certs/admin.pem",
            "-key",    "/usr/share/wazuh-indexer/config/certs/admin-key.pem",
            "-p", "9200", "-icl",
        ],
        environment={"JAVA_HOME": "/usr/share/wazuh-indexer/jdk"},
    )
    output = result.output.decode("utf-8", errors="replace") if result.output else ""
    if result.exit_code == 0 and "Done with success" in output:
        logger.info("OpenSearch Security initialized successfully")
        return True
    logger.warning("securityadmin.sh failed (exit %d): %s", result.exit_code, output[-800:])
    return False


def _wait_for_dashboard(session, sid: str, timeout: int = 360, step_fn=None) -> None:
    from lab_sessions.models import LabSession

    dash_url = f"https://127.0.0.1:{session.dashboard_port}"
    deadline = time.time() + timeout
    dashboard_up = False

    if step_fn:
        step_fn("Dashboard yuklanmoqda…")
    logger.info("Waiting for dashboard on port %s (up to %ds)", session.dashboard_port, timeout)

    while time.time() < deadline:
        # Phase 1: wait for dashboard HTTP server
        if not dashboard_up:
            try:
                resp = requests.get(dash_url, verify=False, timeout=5, allow_redirects=False)
                if resp.status_code in (200, 302, 401, 403):
                    dashboard_up = True
                    if step_fn:
                        step_fn("Dashboard ishga tushdi, Wazuh API kutilmoqda…")
                    logger.info("Dashboard HTTP is up, waiting for Wazuh API…")
            except Exception:
                pass

        # Phase 2: wait for Wazuh API on manager (port 55000)
        if dashboard_up:
            try:
                resp = requests.get(
                    f"{dash_url}/app/wz-home",
                    verify=False, timeout=5, allow_redirects=False,
                )
                if resp.status_code in (200, 302):
                    session.status = LabSession.STATUS_RUNNING
                    session.status_message = ""
                    session.save(update_fields=["status", "status_message"])
                    logger.info("Session %s is RUNNING", sid)
                    return
            except Exception:
                pass

        time.sleep(10)

    session.status = LabSession.STATUS_ERROR
    session.error_message = "Dashboard did not become ready within timeout."
    session.save(update_fields=["status", "error_message"])
    logger.warning("Session %s timed out waiting for dashboard", sid)


def destroy_session(session_id: str) -> None:
    """Stop and remove all containers, network, and volumes for a session."""
    sid = str(session_id).replace("-", "")[:12]
    thread = threading.Thread(
        target=_destroy_containers,
        args=(sid,),
        daemon=True,
        name=f"wazuh-destroy-{sid}",
    )
    thread.start()


def _destroy_containers(sid: str) -> None:
    try:
        client = _client()
    except RuntimeError as exc:
        logger.warning("Skipping container cleanup — Docker unavailable: %s", exc)
        return

    for prefix in ("wazuh_all_", "wazuh_idx_", "wazuh_mgr_", "wazuh_dash_", "wazuh_agent_"):
        name = f"{prefix}{sid}"
        try:
            c = client.containers.get(name)
            c.stop(timeout=10)
            c.remove(v=False)
            logger.info("Removed container %s", name)
        except docker.errors.NotFound:
            pass
        except Exception as exc:
            logger.warning("Could not remove container %s: %s", name, exc)

    try:
        network = client.networks.get(f"wazuh_{sid}")
        network.remove()
        logger.info("Removed network wazuh_%s", sid)
    except docker.errors.NotFound:
        pass

    for vol_prefix in ("wazuh_data_", "wazuh_ossec_", "wazuh_idx_", "wazuh_api_", "wazuh_etc_", "wazuh_logs_"):
        vol_name = f"{vol_prefix}{sid}"
        try:
            vol = client.volumes.get(vol_name)
            vol.remove()
        except docker.errors.NotFound:
            pass


# ── Cleanup scheduler ─────────────────────────────────────────────────────────

def cleanup_expired_sessions() -> None:
    """Called periodically to remove expired sessions."""
    from lab_sessions.models import LabSession
    from django.utils import timezone

    expired = LabSession.objects.filter(
        status__in=[LabSession.STATUS_RUNNING, LabSession.STATUS_STARTING],
        expires_at__lt=timezone.now(),
    )
    for session in expired:
        logger.info("Auto-expiring session %s for user %s", session.short_id, session.user)
        session.status = LabSession.STATUS_STOPPING
        session.save(update_fields=["status"])
        destroy_session(str(session.session_id))
        session.status = LabSession.STATUS_STOPPED
        session.save(update_fields=["status"])


def start_cleanup_scheduler() -> None:
    """Start background cleanup thread — called once from AppConfig.ready()."""
    def _loop():
        while True:
            time.sleep(60)
            try:
                cleanup_expired_sessions()
            except Exception as exc:
                logger.warning("Cleanup error: %s", exc)

    t = threading.Thread(target=_loop, daemon=True, name="session-cleanup")
    t.start()
    logger.info("Session cleanup scheduler started")
