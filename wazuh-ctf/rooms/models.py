from django.db import models
from django.contrib.auth.models import User


class Room(models.Model):
    DIFFICULTY_CHOICES = [
        ("easy", "Easy"),
        ("medium", "Medium"),
        ("hard", "Hard"),
    ]

    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default="easy")
    icon = models.CharField(max_length=50, default="shield")
    has_lab = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def total_points(self):
        return sum(
            q.points
            for task in self.tasks.all()
            for q in task.questions.all()
        )

    def user_points(self, user):
        if not user.is_authenticated:
            return 0
        return sum(
            q.points
            for task in self.tasks.all()
            for q in task.questions.all()
            if UserProgress.objects.filter(user=user, question=q).exists()
        )

    def __str__(self):
        return self.title


class Task(models.Model):
    room = models.ForeignKey(Room, related_name="tasks", on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField()
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return f"{self.room.title} — {self.title}"


class Question(models.Model):
    task = models.ForeignKey(Task, related_name="questions", on_delete=models.CASCADE)
    text = models.TextField()
    answer = models.CharField(max_length=500)
    hint = models.TextField(blank=True)
    points = models.PositiveIntegerField(default=10)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order"]

    def check_answer(self, submitted: str) -> bool:
        return self.answer.strip().lower() == submitted.strip().lower()

    def __str__(self):
        return self.text[:60]


class UserProgress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="progress")
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "question")

    def __str__(self):
        return f"{self.user.username} — {self.question}"
