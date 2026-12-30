from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Task, TaskAssignee, TaskHistory

User = get_user_model()


class TaskApiTests(APITestCase):
    def setUp(self):
        self.leader = User.objects.create_user(
            username='lead', password='StrongPass123!', role=User.Role.LEADER
        )
        self.assistant = User.objects.create_user(
            username='assistant-task', password='StrongPass123!',
            role=User.Role.LEADER_ASSISTANT, manager=self.leader
        )
        self.employee = User.objects.create_user(
            username='worker-task', password='StrongPass123!',
            role=User.Role.EMPLOYEE, manager=self.assistant
        )
        self.other = User.objects.create_user(
            username='other-worker', password='StrongPass123!', role=User.Role.EMPLOYEE
        )

    def create_payload(self, ids=None):
        return {
            'title': 'Hisobot tayyorlash',
            'description': 'Oylik hisobotni tayyorlash',
            'priority': Task.Priority.HIGH,
            'due_at': (timezone.now() + timedelta(days=2)).isoformat(),
            'assignee_ids': ids or [self.assistant.id],
        }

    def test_leader_assigns_task_to_direct_assistant(self):
        self.client.force_authenticate(self.leader)
        response = self.client.post('/api/tasks/', self.create_payload(), format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(response.data['assignees']), 1)
        self.assertEqual(response.data['assignees'][0]['user'], self.assistant.id)
        self.assertEqual(TaskHistory.objects.filter(task_id=response.data['id']).count(), 1)

    def test_assistant_cannot_assign_to_non_direct_employee(self):
        self.client.force_authenticate(self.assistant)
        response = self.client.post('/api/tasks/', self.create_payload([self.other.id]), format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_group_assignments_are_tracked_per_employee(self):
        second = User.objects.create_user(
            username='worker-second', password='StrongPass123!',
            role=User.Role.EMPLOYEE, manager=self.assistant
        )
        self.client.force_authenticate(self.assistant)
        response = self.client.post(
            '/api/tasks/', self.create_payload([self.employee.id, second.id]), format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(TaskAssignee.objects.filter(task_id=response.data['id']).count(), 2)

    def test_assignee_can_accept_start_and_submit(self):
        self.client.force_authenticate(self.leader)
        created = self.client.post('/api/tasks/', self.create_payload(), format='json')
        task_id = created.data['id']

        self.client.force_authenticate(self.assistant)
        self.assertEqual(self.client.post(f'/api/tasks/{task_id}/accept/', {}, format='json').status_code, 200)
        self.assertEqual(self.client.post(f'/api/tasks/{task_id}/start/', {}, format='json').status_code, 200)
        progress = self.client.post(f'/api/tasks/{task_id}/progress/', {'progress': 60, 'comment': 'Ish davom etmoqda'}, format='json')
        self.assertEqual(progress.status_code, status.HTTP_200_OK)
        self.assertEqual(progress.data['assignees'][0]['progress'], 60)
        submitted = self.client.post(
            f'/api/tasks/{task_id}/submit/', {'comment': 'Bajarildi'}, format='json'
        )
        self.assertEqual(submitted.status_code, status.HTTP_200_OK)
        self.assertEqual(submitted.data['status'], Task.Status.AWAITING_REVIEW)
        assignment = TaskAssignee.objects.get(task_id=task_id, user=self.assistant)
        self.assertEqual(assignment.progress, 100)
        self.assertEqual(assignment.status, TaskAssignee.Status.SUBMITTED)

    def test_employee_sees_only_tasks_in_own_chain_or_assigned_to_self(self):
        self.client.force_authenticate(self.leader)
        self.client.post('/api/tasks/', self.create_payload(), format='json')
        self.client.force_authenticate(self.other)
        response = self.client.get('/api/tasks/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 0)
