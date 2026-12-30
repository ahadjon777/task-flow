from rest_framework.permissions import BasePermission

from apps.users.permissions import is_administrator
from apps.users.models import User


class CanCreateTask(BasePermission):
    message = 'Topshiriq yaratish faqat administrator, rahbar yoki rahbar yordamchisiga ruxsat etilgan.'

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and (
            is_administrator(user) or user.role in (User.Role.LEADER, User.Role.LEADER_ASSISTANT)
        ))
