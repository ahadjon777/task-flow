from django.contrib import admin

from .models import Task, TaskAssignee, TaskHistory


class TaskAssigneeInline(admin.TabularInline):
    model = TaskAssignee
    extra = 0
    readonly_fields = ('assigned_at', 'accepted_at', 'submitted_at')


class TaskHistoryInline(admin.TabularInline):
    model = TaskHistory
    extra = 0
    can_delete = False
    readonly_fields = ('assignee', 'actor', 'event', 'from_status', 'to_status', 'comment', 'created_at')


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'creator', 'priority', 'status', 'due_at')
    list_filter = ('status', 'priority', 'created_at')
    search_fields = ('title', 'description', 'creator__username')
    inlines = (TaskAssigneeInline, TaskHistoryInline)
