from django.conf import settings
from django.db import models


class Task(models.Model):
    class Priority(models.TextChoices):
        LOW = 'low', 'Past'
        NORMAL = 'normal', 'Oddiy'
        HIGH = 'high', 'Yuqori'
        URGENT = 'urgent', 'Shoshilinch'

    class Status(models.TextChoices):
        ASSIGNED = 'assigned', 'Biriktirilgan'
        IN_PROGRESS = 'in_progress', 'Jarayonda'
        AWAITING_REVIEW = 'awaiting_review', 'Tekshiruvda'
        RETURNED = 'returned', 'Qayta ishlashga qaytarilgan'
        APPROVED = 'approved', 'Tasdiqlangan'
        CANCELLED = 'cancelled', 'Bekor qilingan'

    title = models.CharField(max_length=250, verbose_name='Topshiriq nomi')
    description = models.TextField(blank=True, verbose_name='Topshiriq tavsifi')
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                related_name='created_tasks', verbose_name='Topshiriq beruvchi')
    parent_task = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True,\n                                    related_name='subtasks', verbose_name='Yuqori topshiriq')\n    priority = models.CharField(max_length=16, choices=Priority.choices,
                                default=Priority.NORMAL, verbose_name='Ustuvorlik')
    status = models.CharField(max_length=24, choices=Status.choices,
                              default=Status.ASSIGNED, verbose_name='Holati')
    starts_at = models.DateTimeField(null=True, blank=True, verbose_name='Boshlanish vaqti')
    due_at = models.DateTimeField(verbose_name='Bajarish muddati')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('due_at', '-created_at')
        verbose_name = 'Topshiriq'
        verbose_name_plural = 'Topshiriqlar'

    def __str__(self):
        return self.title


class TaskAssignee(models.Model):
    class Status(models.TextChoices):
        ASSIGNED = 'assigned', 'Biriktirilgan'
        ACCEPTED = 'accepted', 'Qabul qilingan'
        IN_PROGRESS = 'in_progress', 'Bajarilmoqda'
        SUBMITTED = 'submitted', 'Tekshiruvga topshirilgan'
        RETURNED = 'returned', 'Qayta ishlashga qaytarilgan'
        APPROVED = 'approved', 'Qabul qilingan'

    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='assignees')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                             related_name='task_assignments')
    assigned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    related_name='task_assignments_created')
    status = models.CharField(max_length=24, choices=Status.choices,
                              default=Status.ASSIGNED)
    progress = models.PositiveSmallIntegerField(default=0)
    assigned_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ('assigned_at',)
        constraints = [
            models.UniqueConstraint(fields=('task', 'user'), name='unique_task_assignee'),
            models.CheckConstraint(condition=models.Q(progress__gte=0, progress__lte=100),
                                   name='task_assignee_progress_0_100'),
        ]
        verbose_name = 'Topshiriq ijrochisi'
        verbose_name_plural = 'Topshiriq ijrochilari'

    def __str__(self):
        return f'{self.task_id}: {self.user}'


class TaskHistory(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='history')
    assignee = models.ForeignKey(TaskAssignee, on_delete=models.SET_NULL,
                                 null=True, blank=True, related_name='history')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                              related_name='task_history_entries')
    event = models.CharField(max_length=40)
    from_status = models.CharField(max_length=24, blank=True)
    to_status = models.CharField(max_length=24, blank=True)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('created_at', 'id')
        verbose_name = 'Topshiriq tarixi'
        verbose_name_plural = 'Topshiriqlar tarixi'

    def __str__(self):
        return f'{self.task_id}: {self.event}'
