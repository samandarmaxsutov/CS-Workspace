import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from django.conf import settings

from rooms.models import Room


class LabSession(models.Model):
    STATUS_STARTING = "starting"
    STATUS_RUNNING = "running"
    STATUS_STOPPING = "stopping"
    STATUS_STOPPED = "stopped"
    STATUS_ERROR = "error"

    STATUS_CHOICES = [
        (STATUS_STARTING, "Starting"),
        (STATUS_RUNNING, "Running"),
        (STATUS_STOPPING, "Stopping"),
        (STATUS_STOPPED, "Stopped"),
        (STATUS_ERROR, "Error"),
    ]

    session_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="lab_sessions")
    room = models.ForeignKey(Room, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_STARTING)
    status_message = models.CharField(max_length=200, blank=True)
    error_message = models.TextField(blank=True)

    dashboard_port = models.IntegerField()
    ssh_port = models.IntegerField()

    network_id = models.CharField(max_length=100, blank=True)
    container_ids = models.JSONField(default=dict)

    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def save(self, *args, **kwargs):
        if not self.pk and not self.expires_at:
            self.expires_at = timezone.now() + timedelta(
                hours=settings.LAB_SESSION_DURATION_HOURS
            )
        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        return timezone.now() > self.expires_at

    @property
    def time_remaining_seconds(self):
        remaining = (self.expires_at - timezone.now()).total_seconds()
        return max(0, int(remaining))

    @property
    def short_id(self):
        return str(self.session_id)[:8]

    @property
    def is_active(self):
        return self.status in (self.STATUS_STARTING, self.STATUS_RUNNING)

    def __str__(self):
        return f"{self.user.username} — {self.room.title} ({self.status})"

    class Meta:
        ordering = ["-created_at"]
