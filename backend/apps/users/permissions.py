from rest_framework.permissions import BasePermission


def is_administrator(user):
    return bool(user and user.is_authenticated and (user.is_superuser or user.is_staff or user.role == 'admin'))


class IsAdministrator(BasePermission):
    message = 'Ushbu amal faqat administrator uchun ruxsat etilgan.'

    def has_permission(self, request, view):
        return is_administrator(request.user)


class IsAdministratorOrReadOnly(BasePermission):
    message = 'Ma’lumotlarni o‘zgartirish faqat administratorga ruxsat etilgan.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return request.method in ('GET', 'HEAD', 'OPTIONS') or is_administrator(request.user)
