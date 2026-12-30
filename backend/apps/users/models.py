from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Administrator'
        LEADER = 'leader', 'Rahbar'
        LEADER_ASSISTANT = 'leader_assistant', 'Rahbar yordamchisi'
        EMPLOYEE = 'employee', 'Xodim'

    role = models.CharField(max_length=32, choices=Role.choices, default=Role.EMPLOYEE, verbose_name='Tizimdagi roli')
    manager = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True,
                                related_name='subordinates', verbose_name='Bevosita rahbari')
    phone = models.CharField(max_length=30, blank=True, verbose_name='Telefon')
    position = models.CharField(max_length=150, blank=True, verbose_name='Lavozimi')

    class Meta:
        verbose_name = 'Foydalanuvchi'
        verbose_name_plural = 'Foydalanuvchilar'
        ordering = ('last_name', 'first_name', 'username')

    def __str__(self):
        return self.get_full_name().strip() or self.username
