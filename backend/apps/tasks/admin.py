from django.contrib import admin

from .models import DeadlineExtensionRequest, Task, TaskAssignee, TaskAttachment, TaskHistory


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



@admin.register(TaskAttachment)
class TaskAttachmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'task', 'original_name', 'uploaded_by', 'file_size', 'created_at')
    search_fields = ('original_name', 'task__title', 'uploaded_by__username')


@admin.register(DeadlineExtensionRequest)
class DeadlineExtensionRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'task', 'requested_by', 'requested_due_at', 'status', 'reviewed_by')
    list_filter = ('status', 'created_at')
    search_fields = ('task__title', 'requested_by__username', 'reason')
