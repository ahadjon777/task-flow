from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.tasks.models import TaskHistory
from .models import Notification


@receiver(post_save, sender=TaskHistory)
def create_task_notification(sender, instance, created, **kwargs):
    if not created:
        return

    task = instance.task
    event = instance.event
    actor_name = instance.actor.get_full_name() or instance.actor.username
    recipients = set()
    title = 'Topshiriq bo‘yicha yangilik'
    message = task.title

    if event == 'task_created':
        recipients.update(task.assignees.values_list('user_id', flat=True))
        title = 'Yangi topshiriq biriktirildi'
        message = f'{actor_name} sizga “{task.title}” topshirig‘ini berdi.'
    elif event in ('task_accepted', 'task_started', 'progress_updated'):
        recipients.add(task.creator_id)
        titles = {
            'task_accepted': 'Topshiriq qabul qilindi',
            'task_started': 'Topshiriq bajarilishi boshlandi',
            'progress_updated': 'Topshiriq jarayoni yangilandi',
        }
        title = titles[event]
        message = f'{actor_name}: “{task.title}”.'
    elif event == 'task_submitted':
        recipients.add(task.creator_id)
        title = 'Topshiriq tekshiruvga yuborildi'
        message = f'{actor_name} “{task.title}” topshirig‘ini tekshiruvga yubordi.'
    elif event in ('task_returned', 'task_approved'):
        recipients.update(task.assignees.values_list('user_id', flat=True))
        titles = {
            'task_returned': 'Topshiriq qayta ishlashga qaytarildi',
            'task_approved': 'Topshiriq tasdiqlandi',
        }
        title = titles[event]
        message = instance.comment or f'“{task.title}” topshirig‘i holati yangilandi.'
    elif event == 'deadline_extension_requested':
        recipients.add(task.creator_id)
        title = 'Muddatni uzaytirish so‘rovi'
        message = f'{actor_name} “{task.title}” topshirig‘i muddatini uzaytirishni so‘radi.'
    elif event in ('deadline_extension_approved', 'deadline_extension_rejected'):
        extension = task.deadline_requests.order_by('-created_at').first()
        if extension:
            recipients.add(extension.requested_by_id)
        title = 'Muddat so‘rovi ko‘rib chiqildi'
        message = instance.comment or f'“{task.title}” topshirig‘i bo‘yicha qaror: {event}.'
    elif event == 'delegated_task_approved' and task.parent_task_id:
        recipients.add(task.parent_task.creator_id)
        title = 'Quyi topshiriq tasdiqlandi'
        message = f'“{task.title}” quyi topshirig‘i tasdiqlandi.'

    recipients.discard(instance.actor_id)
    for user_id in recipients:
        Notification.objects.create(
            recipient_id=user_id, task=task, event=event,
            title=title, message=message
        )
