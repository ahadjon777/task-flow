from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status

User = get_user_model()


class UserVisibilityTests(APITestCase):
    def setUp(self):
        self.leader = User.objects.create_user(username='leader', password='StrongPass123!', role=User.Role.LEADER)
        self.assistant = User.objects.create_user(username='assistant', password='StrongPass123!', role=User.Role.LEADER_ASSISTANT, manager=self.leader)
        self.employee = User.objects.create_user(username='employee', password='StrongPass123!', role=User.Role.EMPLOYEE, manager=self.assistant)
        self.other = User.objects.create_user(username='other', password='StrongPass123!', role=User.Role.EMPLOYEE)

    def test_leader_sees_entire_subordinate_chain(self):
        self.client.force_authenticate(self.leader)
        response = self.client.get('/api/users/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        returned_ids = {item['id'] for item in response.data['results']} if isinstance(response.data, dict) else {item['id'] for item in response.data}
        self.assertEqual(returned_ids, {self.leader.id, self.assistant.id, self.employee.id})

    def test_employee_sees_only_self(self):
        self.client.force_authenticate(self.employee)
        response = self.client.get('/api/users/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        returned_ids = {item['id'] for item in response.data['results']} if isinstance(response.data, dict) else {item['id'] for item in response.data}
        self.assertEqual(returned_ids, {self.employee.id})

    def test_non_admin_cannot_create_user(self):
        self.client.force_authenticate(self.leader)
        response = self.client.post('/api/users/', {
            'username': 'new-person', 'password': 'StrongPass123!', 'role': User.Role.EMPLOYEE,
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class AuthenticationTests(APITestCase):
    def test_login_returns_jwt_and_user_summary(self):
        User.objects.create_user(username='tester', password='StrongPass123!', role=User.Role.EMPLOYEE)
        response = self.client.post('/api/auth/token/', {
            'username': 'tester', 'password': 'StrongPass123!',
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['user']['role'], User.Role.EMPLOYEE)

    def test_administrator_can_reset_user_password(self):
        administrator = User.objects.create_user(username='administrator', password='StrongPass123!', role=User.Role.ADMIN)
        employee = User.objects.create_user(username='reset-target', password='StrongPass123!', role=User.Role.EMPLOYEE)
        self.client.force_authenticate(administrator)
        response = self.client.post(f'/api/users/{employee.id}/set-password/', {
            'new_password': 'AnotherStrongPass456!'
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        employee.refresh_from_db()
        self.assertTrue(employee.check_password('AnotherStrongPass456!'))
