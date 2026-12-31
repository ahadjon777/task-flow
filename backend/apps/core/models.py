from django.conf import settings
from django.db import models


class Notification(models.Model):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='notifications'
    )
    task = models.ForeignKey(
        'tasks.Task', on_delete=models.CASCADE, null=True, blank=True,
        related_name='notifications'
    )
    event = models.CharField(max_length=60)
    title = models.CharField(max_length=180)
    message = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ('-created_at', '-id')
        indexes = [
            models.Index(fields=('recipient', 'read_at', '-created_at'),
                         name='notif_rec_read_created_idx'),
        ]

    def __str__(self):
        return f'{self.recipient_id}: {self.title}'
