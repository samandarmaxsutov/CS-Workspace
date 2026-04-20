from django.contrib import admin
from rooms.models import Room, Task, Question, UserProgress


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1


class TaskInline(admin.StackedInline):
    model = Task
    extra = 1
    show_change_link = True


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "difficulty", "is_active", "total_points")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [TaskInline]


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "room", "order")
    inlines = [QuestionInline]


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "task", "points", "answer")


@admin.register(UserProgress)
class UserProgressAdmin(admin.ModelAdmin):
    list_display = ("user", "question", "completed_at")
