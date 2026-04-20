from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.contrib import messages

from rooms.models import Room, Task, Question, UserProgress
from lab_sessions.models import LabSession


def home(request):
    rooms = Room.objects.filter(is_active=True)
    return render(request, "home.html", {"rooms": rooms})


@login_required
def room_list(request):
    rooms = Room.objects.filter(is_active=True)
    room_data = []
    for room in rooms:
        total = room.total_points()
        earned = room.user_points(request.user)
        completed = total > 0 and earned >= total
        room_data.append({
            "room": room,
            "total_points": total,
            "earned_points": earned,
            "completed": completed,
            "percent": int(earned / total * 100) if total else 0,
        })
    return render(request, "rooms/room_list.html", {"room_data": room_data})


@login_required
def room_detail(request, slug):
    room = get_object_or_404(Room, slug=slug, is_active=True)
    tasks = room.tasks.prefetch_related("questions").all()

    # Fetch all completed question IDs for this user in this room
    completed_ids = set(
        UserProgress.objects.filter(
            user=request.user,
            question__task__room=room,
        ).values_list("question_id", flat=True)
    )

    # Active session for this room
    active_session = LabSession.objects.filter(
        user=request.user,
        room=room,
        status__in=[LabSession.STATUS_STARTING, LabSession.STATUS_RUNNING],
    ).first()

    return render(request, "rooms/room_detail.html", {
        "room": room,
        "tasks": tasks,
        "completed_ids": completed_ids,
        "active_session": active_session,
        "total_points": room.total_points(),
        "earned_points": room.user_points(request.user),
    })


@login_required
@require_POST
def submit_answer(request, question_id):
    question = get_object_or_404(Question, pk=question_id)
    submitted = request.POST.get("answer", "").strip()
    already_done = UserProgress.objects.filter(
        user=request.user, question=question
    ).exists()

    if already_done:
        return HttpResponse(_answer_fragment(question, correct=True, request=request))

    correct = question.check_answer(submitted)
    if correct:
        UserProgress.objects.get_or_create(user=request.user, question=question)

    return HttpResponse(_answer_fragment(question, correct=correct, request=request))


def _answer_fragment(question, correct: bool, request) -> str:
    if correct:
        room = question.task.room
        earned = room.user_points(request.user)
        total = room.total_points()
        pct = int(earned / total * 100) if total else 0
        # Out-of-band swaps refresh the sidebar score atomically with the answer.
        oob = (
            f'<div id="score-progress-fill" class="sidebar-progress-fill" '
            f'hx-swap-oob="true" style="width: {pct}%"></div>'
            f'<span id="score-progress-label" class="sidebar-progress-label" '
            f'hx-swap-oob="true">{earned} / {total} ball</span>'
            f'<div id="score-badge" class="score-badge" '
            f'hx-swap-oob="true">{earned} / {total} ball</div>'
        )
        return (
            f'<div class="answer-result correct" id="answer-{question.id}">'
            f'<span class="icon">✓</span> To\'g\'ri! +{question.points} ball'
            f"</div>{oob}"
        )
    hint_html = (
        f'<div class="hint">💡 Maslahat: {question.hint}</div>' if question.hint else ""
    )
    return (
        f'<div class="answer-result wrong" id="answer-{question.id}">'
        f'<span class="icon">✗</span> Noto\'g\'ri, qayta urinib ko\'ring.'
        f"{hint_html}"
        f"</div>"
    )
