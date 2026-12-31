from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.tasks.models import TaskHistory
from .models import Notification


@receiver(post_save, sender=Notification)
def publish_notification(sender, instance, created, **kwargs):
    if not created:
        return
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    payload = {
        'id': instance.pk,
        'task_id': instance.task_id,
        'event': instance.event,
        'title': instance.title,
        'message': instance.message,
        'created_at': instance.created_at.isoformat(),
        'read_at': instance.read_at.isoformat() if instance.read_at else None,
    }
    try:
        async_to_sync(channel_layer.group_send)(
            f'notifications_user_{instance.recipient_id}',
            {'type': 'notification.created', 'notification': payload},
        )
    except Exception:
        # The persisted notification remains available through the REST API.
        pass


@receiver(post_save, sender=TaskHistory)
def create_task_notification(sender, instance, created, **kwargs):
    if not created:
        return
    task, event = instance.task, instance.event
    actor_name = instance.actor.get_full_name() or instance.actor.username
    recipients, title, message = set(), 'Topshiriq bo‘yicha yangilik', task.title
    if event == 'task_created':
        recipients.update(task.assignees.values_list('user_id', flat=True))
        title, message = 'Yangi topshiriq biriktirildi', f'{actor_name} sizga “{task.title}” topshirig‘ini berdi.'
    elif event in ('task_accepted', 'task_started', 'progress_updated'):
        recipients.add(task.creator_id)
        title = {'task_accepted': 'Topshiriq qabul qilindi', 'task_started': 'Topshiriq bajarilishi boshlandi', 'progress_updated': 'Topshiriq jarayoni yangilandi'}[event]
        message = f'{actor_name}: “{task.title}”.'
    elif event == 'task_submitted':
        recipients.add(task.creator_id)
        title, message = 'Topshiriq tekshiruvga yuborildi', f'{actor_name} “{task.title}” topshirig‘ini tekshiruvga yubordi.'
    elif event in ('task_returned', 'task_approved'):
        recipients.update(task.assignees.values_list('user_id', flat=True))
        title = {'task_returned': 'Topshiriq qayta ishlashga qaytarildi', 'task_approved': 'Topshiriq tasdiqlandi'}[event]
        message = instance.comment or f'“{task.title}” topshirig‘i holati yangilandi.'
    elif event == 'deadline_extension_requested':
        recipients.add(task.creator_id)
        title, message = 'Muddatni uzaytirish so‘rovi', f'{actor_name} “{task.title}” topshirig‘i muddatini uzaytirishni so‘radi.'
    elif event in ('deadline_extension_approved', 'deadline_extension_rejected'):
        extension = task.deadline_requests.order_by('-created_at').first()
        if extension:
            recipients.add(extension.requested_by_id)
        title = 'Muddat so‘rovi ko‘rib chiqildi'
        message = instance.comment or f'“{task.title}” topshirig‘i bo‘yicha qaror: {event}.'
    elif event == 'delegated_task_approved' and task.parent_task_id:
        recipients.add(task.parent_task.creator_id)
        title, message = 'Quyi topshiriq tasdiqlandi', f'“{task.title}” quyi topshirig‘i tasdiqlandi.'
    recipients.discard(instance.actor_id)
    for user_id in recipients:
        Notification.objects.create(
            recipient_id=user_id, task=task, event=event, title=title, message=message
        )
