from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.tasks.models import Task, TaskAssignee, TaskHistory
from .models import Notification

User = get_user_model()


class NotificationApiTests(APITestCase):
    def setUp(self):
        self.leader = User.objects.create_user(
            username='notify-lead', password='StrongPass123!', role=User.Role.LEADER
        )
        self.worker = User.objects.create_user(
            username='notify-worker', password='StrongPass123!',
            role=User.Role.EMPLOYEE, manager=self.leader
        )
        self.other = User.objects.create_user(
            username='notify-other', password='StrongPass123!', role=User.Role.EMPLOYEE
        )
        self.task = Task.objects.create(
            title='Bildirishnoma testi', creator=self.leader,
            due_at=timezone.now() + timedelta(days=2)
        )
        self.assignment = TaskAssignee.objects.create(
            task=self.task, user=self.worker, assigned_by=self.leader
        )

    def test_task_created_history_notifies_assignee(self):
        TaskHistory.objects.create(
            task=self.task, actor=self.leader, event='task_created',
            to_status=Task.Status.ASSIGNED
        )
        self.assertTrue(Notification.objects.filter(
            recipient=self.worker, task=self.task, event='task_created'
        ).exists())
        self.assertFalse(Notification.objects.filter(recipient=self.leader).exists())

    def test_user_can_list_and_mark_own_notifications_read(self):
        notification = Notification.objects.create(
            recipient=self.worker, task=self.task, event='task_created',
            title='Yangi topshiriq', message='Topshiriq sizga biriktirildi.'
        )
        self.client.force_authenticate(self.worker)
        response = self.client.get('/api/notifications/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['unread_count'], 1)
        self.assertEqual(response.data['results'][0]['id'], notification.id)

        marked = self.client.post(f'/api/notifications/{notification.id}/read/', {}, format='json')
        self.assertEqual(marked.status_code, 200)
        notification.refresh_from_db()
        self.assertIsNotNone(notification.read_at)

    def test_user_cannot_read_another_users_notification(self):
        notification = Notification.objects.create(
            recipient=self.worker, task=self.task, event='task_created',
            title='Private', message='Only for worker'
        )
        self.client.force_authenticate(self.other)
        response = self.client.post(
            f'/api/notifications/{notification.id}/read/', {}, format='json'
        )
        self.assertEqual(response.status_code, 404)
        notification.refresh_from_db()
        self.assertIsNone(notification.read_at)

    def test_read_all_marks_only_current_users_notifications(self):
        own = Notification.objects.create(
            recipient=self.worker, task=self.task, event='task_created',
            title='Own', message='Own message'
        )
        other = Notification.objects.create(
            recipient=self.other, task=self.task, event='task_created',
            title='Other', message='Other message'
        )
        self.client.force_authenticate(self.worker)
        response = self.client.post('/api/notifications/read-all/', {}, format='json')
        self.assertEqual(response.status_code, 200)
        own.refresh_from_db()
        other.refresh_from_db()
        self.assertIsNotNone(own.read_at)
        self.assertIsNone(other.read_at)

from asgiref.sync import async_to_sync
from channels.testing import WebsocketCommunicator
from django.test import TransactionTestCase
from rest_framework_simplejwt.tokens import RefreshToken

from config.asgi import application


class NotificationWebSocketTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.worker = User.objects.create_user(
            username='ws-worker', password='StrongPass123!', role=User.Role.EMPLOYEE
        )
        self.other = User.objects.create_user(
            username='ws-other', password='StrongPass123!', role=User.Role.EMPLOYEE
        )

    def test_authenticated_user_receives_only_own_notification_stream(self):
        token = str(RefreshToken.for_user(self.worker).access_token)

        async def scenario():
            communicator = WebsocketCommunicator(
                application,
                '/ws/notifications/',
                subprotocols=['taskflow', token],
                headers=[(b'host', b'localhost')],
            )
            connected, protocol = await communicator.connect()
            self.assertTrue(connected)
            self.assertEqual(protocol, 'taskflow')
            return communicator

        communicator = async_to_sync(scenario)()
        try:
            notification = Notification.objects.create(
                recipient=self.worker, event='task_created',
                title='Yangi topshiriq', message='Sizga yangi topshiriq biriktirildi.'
            )
            received = async_to_sync(communicator.receive_json_from)()
            self.assertEqual(received['id'], notification.id)
            self.assertEqual(received['title'], notification.title)

            Notification.objects.create(
                recipient=self.other, event='task_created',
                title='Boshqa foydalanuvchi', message='Bu xabar boshqa foydalanuvchiga tegishli.'
            )
            async_to_sync(communicator.send_json_to)({'type': 'ping'})
            # The consumer does not echo client messages or expose another user's events.
            with self.assertRaises(TimeoutError):
                async_to_sync(communicator.receive_nothing)()
        finally:
            async_to_sync(communicator.disconnect)()
