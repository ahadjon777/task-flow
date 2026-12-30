from datetime import timedelta
from django.core.files.uploadedfile import SimpleUploadedFile

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import DeadlineExtensionRequest, Task, TaskAssignee, TaskAttachment, TaskHistory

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
        self.assertEqual(len(response.data), 0)


    def test_assistant_reviews_all_subtasks_before_leader_reviews_parent(self):
        self.client.force_authenticate(self.leader)
        parent_payload = self.create_payload([self.assistant.id])
        parent_payload['due_at'] = (timezone.now() + timedelta(days=4)).isoformat()
        parent_response = self.client.post('/api/tasks/', parent_payload, format='json')
        parent_id = parent_response.data['id']

        self.client.force_authenticate(self.assistant)
        self.client.post(f'/api/tasks/{parent_id}/accept/', {}, format='json')
        self.client.post(f'/api/tasks/{parent_id}/start/', {}, format='json')

        child_payload = self.create_payload([self.employee.id])
        child_payload['parent_task_id'] = parent_id
        first_child = self.client.post('/api/tasks/', child_payload, format='json')
        second_child = self.client.post('/api/tasks/', child_payload, format='json')
        self.assertEqual(first_child.status_code, status.HTTP_201_CREATED, first_child.data)
        self.assertEqual(second_child.status_code, status.HTTP_201_CREATED, second_child.data)

        self.client.force_authenticate(self.employee)
        for child in (first_child.data, second_child.data):
            child_id = child['id']
            self.client.post(f'/api/tasks/{child_id}/accept/', {}, format='json')
            self.client.post(f'/api/tasks/{child_id}/start/', {}, format='json')
            submitted = self.client.post(
                f'/api/tasks/{child_id}/submit/', {'comment': 'Bajarildi'}, format='json'
            )
            self.assertEqual(submitted.status_code, status.HTTP_200_OK)

            self.client.force_authenticate(self.assistant)
            reviewed = self.client.post(
                f'/api/tasks/{child_id}/review/',
                {'decision': 'approved', 'comment': 'Tekshirildi'}, format='json'
            )
            self.assertEqual(reviewed.status_code, status.HTTP_200_OK)
            if child['id'] == first_child.data['id']:
                parent = Task.objects.get(pk=parent_id)
                self.assertEqual(parent.status, Task.Status.IN_PROGRESS)
                self.assertEqual(
                    parent.assignees.get(user=self.assistant).status,
                    TaskAssignee.Status.IN_PROGRESS
                )
            self.client.force_authenticate(self.employee)

        parent = Task.objects.get(pk=parent_id)
        self.assertEqual(parent.status, Task.Status.AWAITING_REVIEW)
        self.assertEqual(
            parent.assignees.get(user=self.assistant).status,
            TaskAssignee.Status.SUBMITTED
        )

        self.client.force_authenticate(self.leader)
        final = self.client.post(
            f'/api/tasks/{parent_id}/review/',
            {'decision': 'approved', 'comment': 'Yakuniy tasdiq'}, format='json'
        )
        self.assertEqual(final.status_code, status.HTTP_200_OK)
        self.assertEqual(final.data['status'], Task.Status.APPROVED)

    def test_review_return_requires_reason_and_only_creator_can_review(self):
        self.client.force_authenticate(self.leader)
        created = self.client.post('/api/tasks/', self.create_payload(), format='json')
        task_id = created.data['id']
        self.client.force_authenticate(self.assistant)
        self.client.post(f'/api/tasks/{task_id}/accept/', {}, format='json')
        self.client.post(f'/api/tasks/{task_id}/start/', {}, format='json')
        self.client.post(f'/api/tasks/{task_id}/submit/', {}, format='json')

        forbidden = self.client.post(
            f'/api/tasks/{task_id}/review/',
            {'decision': 'approved'}, format='json'
        )
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(self.leader)
        missing_reason = self.client.post(
            f'/api/tasks/{task_id}/review/',
            {'decision': 'returned'}, format='json'
        )
        self.assertEqual(missing_reason.status_code, status.HTTP_400_BAD_REQUEST)
        returned = self.client.post(
            f'/api/tasks/{task_id}/review/',
            {'decision': 'returned', 'comment': 'Hisobotni to‘ldiring'}, format='json'
        )
        self.assertEqual(returned.status_code, status.HTTP_200_OK)
        self.assertEqual(returned.data['status'], Task.Status.RETURNED)


    def test_assignee_can_upload_attachment(self):
        self.client.force_authenticate(self.leader)
        created = self.client.post('/api/tasks/', self.create_payload(), format='json')
        task_id = created.data['id']
        self.client.force_authenticate(self.assistant)
        upload = SimpleUploadedFile('hisobot.pdf', b'%PDF-1.4 sample', content_type='application/pdf')
        response = self.client.post(
            f'/api/tasks/{task_id}/attachments/', {'file': upload}, format='multipart'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(TaskAttachment.objects.filter(task_id=task_id).count(), 1)
        attachment_id = response.data['id']
        download = self.client.get(f'/api/tasks/{task_id}/attachments/{attachment_id}/download/')
        self.assertEqual(download.status_code, status.HTTP_200_OK)
        self.assertEqual(b''.join(download.streaming_content), b'%PDF-1.4 sample')

    def test_assignee_requests_deadline_extension_and_leader_approves(self):
        self.client.force_authenticate(self.leader)
        created = self.client.post('/api/tasks/', self.create_payload(), format='json')
        task_id = created.data['id']
        old_due = Task.objects.get(pk=task_id).due_at
        new_due = old_due + timedelta(days=3)

        self.client.force_authenticate(self.assistant)
        request_response = self.client.post(
            f'/api/tasks/{task_id}/deadline-requests/',
            {'requested_due_at': new_due.isoformat(), 'reason': 'Qo‘shimcha vaqt kerak'},
            format='json'
        )
        self.assertEqual(request_response.status_code, status.HTTP_201_CREATED, request_response.data)
        request_id = request_response.data['id']

        self.client.force_authenticate(self.leader)
        reviewed = self.client.post(
            f'/api/tasks/{task_id}/review-deadline/',
            {'request_id': request_id, 'decision': 'approved', 'comment': 'Ma’qullandi'},
            format='json'
        )
        self.assertEqual(reviewed.status_code, status.HTTP_200_OK, reviewed.data)
        self.assertEqual(reviewed.data['status'], DeadlineExtensionRequest.Status.APPROVED)
        self.assertEqual(Task.objects.get(pk=task_id).due_at, new_due)
