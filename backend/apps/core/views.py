from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.http import JsonResponse
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.exceptions import NotFound

from apps.tasks.models import Task, TaskAssignee
from .models import Notification
from .serializers import NotificationSerializer


User = get_user_model()


def health_check(request):
    return JsonResponse({
        'status': 'ok',
        'service': 'TASKFLOW API',
        'timestamp': timezone.now().isoformat(),
    })


def visible_user_ids(user):
    if user.is_staff or user.is_superuser or user.role == User.Role.ADMIN:
        return None
    visible = {user.pk}
    frontier = {user.pk}
    while frontier:
        children = set(
            User.objects.filter(manager_id__in=frontier).values_list('id', flat=True)
        ) - visible
        visible.update(children)
        frontier = children
    return visible


class NotificationListView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        items = Notification.objects.filter(recipient=request.user).select_related('task')[:100]
        unread_count = Notification.objects.filter(
            recipient=request.user, read_at__isnull=True
        ).count()
        return Response({
            'unread_count': unread_count,
            'results': NotificationSerializer(items, many=True).data,
        })


class NotificationReadView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request, pk):
        updated = Notification.objects.filter(
            pk=pk, recipient=request.user, read_at__isnull=True
        ).update(read_at=timezone.now())
        if not updated and not Notification.objects.filter(pk=pk, recipient=request.user).exists():
            raise NotFound('Bildirishnoma topilmadi.')
        return Response({'status': 'read'})


class NotificationReadAllView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        updated = Notification.objects.filter(
            recipient=request.user, read_at__isnull=True
        ).update(read_at=timezone.now())
        return Response({'status': 'ok', 'updated': updated})


class ReportSummaryView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        tasks = Task.objects.all()
        visible_ids = visible_user_ids(request.user)
        if visible_ids is not None:
            tasks = tasks.filter(
                Q(creator_id__in=visible_ids) |
                Q(assignees__user_id__in=visible_ids)
            ).distinct()

        date_from = request.query_params.get('from')
        date_to = request.query_params.get('to')
        if date_from:
            tasks = tasks.filter(created_at__date__gte=date_from)
        if date_to:
            tasks = tasks.filter(created_at__date__lte=date_to)

        now = timezone.now()
        active = ~Q(status__in=(Task.Status.APPROVED, Task.Status.CANCELLED))
        totals = tasks.aggregate(
            total=Count('id', distinct=True),
            assigned=Count('id', filter=Q(status=Task.Status.ASSIGNED), distinct=True),
            in_progress=Count('id', filter=Q(status=Task.Status.IN_PROGRESS), distinct=True),
            awaiting_review=Count('id', filter=Q(status=Task.Status.AWAITING_REVIEW), distinct=True),
            returned=Count('id', filter=Q(status=Task.Status.RETURNED), distinct=True),
            approved=Count('id', filter=Q(status=Task.Status.APPROVED), distinct=True),
            overdue=Count('id', filter=active & Q(due_at__lt=now), distinct=True),
        )

        assignments = TaskAssignee.objects.filter(task__in=tasks).select_related('user')
        if visible_ids is not None:
            assignments = assignments.filter(user_id__in=visible_ids)
        employees = assignments.values(
            'user_id', 'user__username', 'user__first_name', 'user__last_name',
            'user__position'
        ).annotate(
            assigned=Count('id'),
            submitted=Count('id', filter=Q(status=TaskAssignee.Status.SUBMITTED)),
            approved=Count('id', filter=Q(status=TaskAssignee.Status.APPROVED)),
            returned=Count('id', filter=Q(status=TaskAssignee.Status.RETURNED)),
            in_progress=Count('id', filter=Q(status__in=(
                TaskAssignee.Status.ACCEPTED, TaskAssignee.Status.IN_PROGRESS
            ))),
        ).order_by('-assigned', 'user__last_name')

        employee_rows = []
        for item in employees:
            full_name = f"{item['user__first_name']} {item['user__last_name']}".strip()
            employee_rows.append({
                'user_id': item['user_id'],
                'name': full_name or item['user__username'],
                'position': item['user__position'],
                'assigned': item['assigned'],
                'in_progress': item['in_progress'],
                'submitted': item['submitted'],
                'approved': item['approved'],
                'returned': item['returned'],
            })

        return Response({
            'generated_at': now.isoformat(),
            'period': {'from': date_from, 'to': date_to},
            'totals': totals,
            'employees': employee_rows,
        })
