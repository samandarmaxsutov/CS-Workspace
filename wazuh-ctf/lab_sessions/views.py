import json
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.http import HttpResponse, JsonResponse
from django.conf import settings
from django.utils import timezone

from rooms.models import Room
from lab_sessions.models import LabSession
from lab_sessions import docker_manager


@login_required
@require_POST
def start_session(request, room_slug):
    room = get_object_or_404(Room, slug=room_slug, is_active=True)

    # Only one active session per user per room
    existing = LabSession.objects.filter(
        user=request.user,
        room=room,
        status__in=[LabSession.STATUS_STARTING, LabSession.STATUS_RUNNING],
    ).first()
    if existing:
        return redirect("room_detail", slug=room_slug)

    # Check global capacity
    active_count = LabSession.objects.filter(
        status__in=[LabSession.STATUS_STARTING, LabSession.STATUS_RUNNING]
    ).count()
    if active_count >= settings.LAB_MAX_CONCURRENT_SESSIONS:
        return HttpResponse(
            '<div class="flash error">Lab to\'liq band. Biroz kutib, qayta urinib ko\'ring.</div>',
            status=503,
        )

    try:
        dash_port, ssh_port = docker_manager.allocate_ports()
    except RuntimeError as e:
        return HttpResponse(
            f'<div class="flash error">{e}</div>', status=503
        )

    session = LabSession.objects.create(
        user=request.user,
        room=room,
        dashboard_port=dash_port,
        ssh_port=ssh_port,
        expires_at=timezone.now() + timezone.timedelta(
            hours=settings.LAB_SESSION_DURATION_HOURS
        ),
    )

    docker_manager.start_session_async(str(session.session_id))
    return redirect("room_detail", slug=room_slug)


@login_required
@require_POST
def stop_session(request, session_id):
    session = get_object_or_404(
        LabSession, session_id=session_id, user=request.user
    )
    room_slug = session.room.slug

    session.status = LabSession.STATUS_STOPPING
    session.save(update_fields=["status"])

    docker_manager.destroy_session(str(session.session_id))

    session.status = LabSession.STATUS_STOPPED
    session.save(update_fields=["status"])

    return redirect("room_detail", slug=room_slug)


@login_required
def session_status(request, session_id):
    """HTMX polling endpoint — returns a status fragment."""
    session = get_object_or_404(
        LabSession, session_id=session_id, user=request.user
    )
    return render(request, "lab_sessions/status_fragment.html", {
        "session": session,
        "wazuh_admin_password": settings.WAZUH_ADMIN_PASSWORD,
    })


@login_required
def extend_session(request, session_id):
    session = get_object_or_404(
        LabSession, session_id=session_id, user=request.user
    )
    if session.status == LabSession.STATUS_RUNNING:
        session.expires_at = timezone.now() + timezone.timedelta(
            hours=settings.LAB_SESSION_DURATION_HOURS
        )
        session.save(update_fields=["expires_at"])
    return HttpResponse(status=204)
