from django.apps import AppConfig


class LabSessionsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "lab_sessions"

    def ready(self):
        import os
        if os.environ.get("RUN_MAIN") == "true" or not os.environ.get("RUN_MAIN"):
            from lab_sessions.docker_manager import start_cleanup_scheduler
            start_cleanup_scheduler()
