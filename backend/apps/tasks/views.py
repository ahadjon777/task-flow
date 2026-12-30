from django.contrib.auth import get_user_model
from django.http import FileResponse
from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import DeadlineExtensionRequest, Task, TaskAssignee, TaskAttachment, TaskHistory
from .permissions import CanCreateTask
from .serializers import (TaskActionSerializer, TaskCreateSerializer, TaskProgressSerializer,
                          TaskReadSerializer, TaskReviewSerializer, TaskAttachmentSerializer,
                          DeadlineExtensionRequestSerializer, DeadlineReviewSerializer)

User = get_user_model()


def subordinate_ids(user):
    visible = {user.pk}
    frontier = {user.pk}
    while frontier:
        children = set(User.objects.filter(manager_id__in=frontier).values_list('id', flat=True))
        children -= visible
        visible.update(children)
        frontier = children
    return visible


class TaskViewSet(viewsets.ModelViewSet):
    permission_classes = (IsAuthenticated,)
    http_method_names = ('get', 'post', 'head', 'options')

    def get_queryset(self):
        user = self.request.user
        qs = Task.objects.select_related('creator').prefetch_related(
            'assignees__user', 'history__actor'
        ).distinct()
        if is_admin := (user.is_staff or user.is_superuser or user.role == User.Role.ADMIN):
            return qs
        visible_ids = subordinate_ids(user)
        return qs.filter(
            models_q_creator_or_assignee(visible_ids)
        )

    def get_serializer_class(self):
        if self.action == 'create':
            return TaskCreateSerializer
        return TaskReadSerializer

    def get_permissions(self):
        if self.action == 'create':
            return (IsAuthenticated(), CanCreateTask())
        return (IsAuthenticated(),)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            task = serializer.save()
        return Response(TaskReadSerializer(task, context=self.get_serializer_context()).data,
                        status=status.HTTP_201_CREATED)

    def _get_my_assignment(self, task):
        try:
            return task.assignees.get(user=self.request.user)
        except TaskAssignee.DoesNotExist:
            raise PermissionDenied('Bu topshiriq sizga biriktirilmagan.')

    def _change_assignment(self, request, task, new_status, event, progress=None):
        assignment = self._get_my_assignment(task)
        allowed = {
            TaskAssignee.Status.ACCEPTED: (TaskAssignee.Status.ASSIGNED,),
            TaskAssignee.Status.IN_PROGRESS: (
                TaskAssignee.Status.ASSIGNED, TaskAssignee.Status.ACCEPTED,
                TaskAssignee.Status.RETURNED,
            ),
            TaskAssignee.Status.SUBMITTED: (
                TaskAssignee.Status.IN_PROGRESS, TaskAssignee.Status.ACCEPTED,
            ),
        }
        if assignment.status not in allowed[new_status]:
            raise ValidationError({'status': 'Topshiriqning joriy holatidan bu amalni bajarib bo‘lmaydi.'})
        old_status = assignment.status
        assignment.status = new_status
        if new_status == TaskAssignee.Status.ACCEPTED and not assignment.accepted_at:
            assignment.accepted_at = timezone.now()
        if new_status == TaskAssignee.Status.SUBMITTED:
            assignment.progress = 100
            assignment.submitted_at = timezone.now()
        elif progress is not None:
            assignment.progress = progress
        assignment.save()

        all_submitted = not task.assignees.exclude(
            status__in=(TaskAssignee.Status.SUBMITTED, TaskAssignee.Status.APPROVED)
        ).exists()
        task.status = Task.Status.AWAITING_REVIEW if all_submitted else Task.Status.IN_PROGRESS
        task.save(update_fields=('status', 'updated_at'))
        TaskHistory.objects.create(
            task=task, assignee=assignment, actor=request.user, event=event,
            from_status=old_status, to_status=new_status,
            comment=request.data.get('comment', '')
        )
        task.refresh_from_db()
        task._prefetched_objects_cache = {}
        return Response(TaskReadSerializer(task, context=self.get_serializer_context()).data)

    @action(detail=True, methods=('post',))
    def accept(self, request, pk=None):
        return self._change_assignment(request, self.get_object(),
                                       TaskAssignee.Status.ACCEPTED, 'task_accepted')

    @action(detail=True, methods=('post',))
    def start(self, request, pk=None):
        return self._change_assignment(request, self.get_object(),
                                       TaskAssignee.Status.IN_PROGRESS, 'task_started')

    @action(detail=True, methods=('post',))
    def submit(self, request, pk=None):
        serializer = TaskActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return self._change_assignment(request, self.get_object(),
                                       TaskAssignee.Status.SUBMITTED, 'task_submitted')



    @action(detail=True, methods=('post',))
    def review(self, request, pk=None):
        serializer = TaskReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = self.get_object()
        user = request.user
        admin = user.is_staff or user.is_superuser or user.role == User.Role.ADMIN
        if task.creator_id != user.id and not admin:
            raise PermissionDenied('Topshiriqni faqat uni bergan rahbar yoki yordamchi tekshirishi mumkin.')
        if task.status != Task.Status.AWAITING_REVIEW:
            raise ValidationError({'status': 'Topshiriq hozir tekshiruv holatida emas.'})

        decision = serializer.validated_data['decision']
        comment = serializer.validated_data.get('comment', '')
        old_status = task.status
        with transaction.atomic():
            if decision == 'returned':
                task.status = Task.Status.RETURNED
                task.save(update_fields=('status', 'updated_at'))
                task.assignees.update(status=TaskAssignee.Status.RETURNED)
                event = 'task_returned'
                new_status = Task.Status.RETURNED
            else:
                task.status = Task.Status.APPROVED
                task.save(update_fields=('status', 'updated_at'))
                task.assignees.update(status=TaskAssignee.Status.APPROVED)
                event = 'task_approved'
                new_status = Task.Status.APPROVED

                if task.parent_task_id:
                    parent_assignment = TaskAssignee.objects.select_for_update().filter(
                        task=task.parent_task, user=task.creator
                    ).first()
                    if parent_assignment:
                        parent_old_status = parent_assignment.status
                        pending_siblings = task.parent_task.subtasks.filter(
                            creator=task.creator
                        ).exclude(status=Task.Status.APPROVED).exists()
                        if not pending_siblings:
                            parent_assignment.status = TaskAssignee.Status.SUBMITTED
                            parent_assignment.progress = 100
                            parent_assignment.submitted_at = timezone.now()
                            parent_assignment.save(update_fields=(
                                'status', 'progress', 'submitted_at'
                            ))
                        all_submitted = not task.parent_task.assignees.exclude(
                            status__in=(TaskAssignee.Status.SUBMITTED, TaskAssignee.Status.APPROVED)
                        ).exists()
                        task.parent_task.status = (
                            Task.Status.AWAITING_REVIEW if all_submitted else Task.Status.IN_PROGRESS
                        )
                        task.parent_task.save(update_fields=('status', 'updated_at'))
                        TaskHistory.objects.create(
                            task=task.parent_task, assignee=parent_assignment,
                            actor=user, event='delegated_task_approved',
                            from_status=parent_old_status,
                            to_status=parent_assignment.status,
                            comment=(
                                'Barcha quyi topshiriqlar tasdiqlandi.'
                                if not pending_siblings
                                else 'Quyi topshiriq tasdiqlandi, boshqa quyi topshiriqlar kutilmoqda.'
                            )
                        )

            TaskHistory.objects.create(
                task=task, actor=user, event=event,
                from_status=old_status, to_status=new_status, comment=comment
            )

        task.refresh_from_db()
        task._prefetched_objects_cache = {}
        return Response(TaskReadSerializer(task, context=self.get_serializer_context()).data)



    @action(detail=True, methods=('get',), url_path=r'attachments/(?P<attachment_id>[^/.]+)/download')
    def download_attachment(self, request, pk=None, attachment_id=None):
        task = self.get_object()
        try:
            attachment = task.attachments.get(pk=attachment_id)
        except TaskAttachment.DoesNotExist:
            raise ValidationError({'attachment_id': 'Fayl topilmadi.'})
        response = FileResponse(
            attachment.file.open('rb'), as_attachment=True,
            filename=attachment.original_name
        )
        return response

    @action(detail=True, methods=('get', 'post'), url_path='attachments')
    def attachments(self, request, pk=None):
        task = self.get_object()
        if request.method == 'GET':
            data = TaskAttachmentSerializer(task.attachments.all(), many=True,
                                            context=self.get_serializer_context()).data
            return Response(data)
        admin = request.user.is_staff or request.user.is_superuser or request.user.role == User.Role.ADMIN
        is_assignee = task.assignees.filter(user=request.user).exists()
        if task.creator_id != request.user.id and not is_assignee and not admin:
            raise PermissionDenied('Bu topshiriqqa fayl biriktirish huquqingiz yo‘q.')
        serializer = TaskAttachmentSerializer(data=request.data, context=self.get_serializer_context())
        serializer.is_valid(raise_exception=True)
        attachment = serializer.save(task=task)
        TaskHistory.objects.create(
            task=task, actor=request.user, event='attachment_added',
            comment=attachment.original_name
        )
        return Response(TaskAttachmentSerializer(
            attachment, context=self.get_serializer_context()
        ).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=('get', 'post'), url_path='deadline-requests')
    def deadline_requests(self, request, pk=None):
        task = self.get_object()
        if request.method == 'GET':
            data = DeadlineExtensionRequestSerializer(
                task.deadline_requests.select_related('requested_by', 'reviewed_by'),
                many=True, context=self.get_serializer_context()
            ).data
            return Response(data)
        if not task.assignees.filter(user=request.user).exists():
            raise PermissionDenied('Muddatni uzaytirishni faqat topshiriq ijrochisi so‘rashi mumkin.')
        serializer = DeadlineExtensionRequestSerializer(
            data=request.data, context={**self.get_serializer_context(), 'task': task}
        )
        serializer.is_valid(raise_exception=True)
        extension = serializer.save()
        TaskHistory.objects.create(
            task=task, actor=request.user, event='deadline_extension_requested',
            comment=f'Yangi muddat: {extension.requested_due_at.isoformat()}. Sabab: {extension.reason}'
        )
        return Response(DeadlineExtensionRequestSerializer(
            extension, context=self.get_serializer_context()
        ).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=('post',), url_path='review-deadline')
    def review_deadline(self, request, pk=None):
        task = self.get_object()
        admin = request.user.is_staff or request.user.is_superuser or request.user.role == User.Role.ADMIN
        if task.creator_id != request.user.id and not admin:
            raise PermissionDenied('Muddat so‘rovini faqat topshiriq beruvchi ko‘rib chiqishi mumkin.')
        serializer = DeadlineReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            extension = task.deadline_requests.get(pk=request.data.get('request_id'))
        except (DeadlineExtensionRequest.DoesNotExist, ValueError, TypeError):
            raise ValidationError({'request_id': 'Muddat so‘rovi topilmadi.'})
        if extension.status != DeadlineExtensionRequest.Status.PENDING:
            raise ValidationError({'status': 'Bu so‘rov avval ko‘rib chiqilgan.'})

        decision = serializer.validated_data['decision']
        comment = serializer.validated_data.get('comment', '')
        if decision == 'approved':
            if task.due_at != extension.current_due_at:
                raise ValidationError({'status': 'Topshiriq muddati oldin o‘zgargan. So‘rovni yangilang.'})
            task.due_at = extension.requested_due_at
            task.save(update_fields=('due_at', 'updated_at'))
            extension.status = DeadlineExtensionRequest.Status.APPROVED
            event = 'deadline_extension_approved'
        else:
            extension.status = DeadlineExtensionRequest.Status.REJECTED
            event = 'deadline_extension_rejected'
        extension.reviewed_by = request.user
        extension.reviewed_at = timezone.now()
        extension.review_comment = comment
        extension.save(update_fields=('status', 'reviewed_by', 'reviewed_at', 'review_comment'))
        TaskHistory.objects.create(
            task=task, actor=request.user, event=event,
            comment=comment or f'Muddat so‘rovi {extension.status}.'
        )
        return Response(DeadlineExtensionRequestSerializer(
            extension, context=self.get_serializer_context()
        ).data)

    @action(detail=True, methods=('post',), url_path='progress')
    def update_progress(self, request, pk=None):
        serializer = TaskProgressSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = self.get_object()
        assignment = self._get_my_assignment(task)
        if assignment.status not in (
            TaskAssignee.Status.ACCEPTED,
            TaskAssignee.Status.IN_PROGRESS,
            TaskAssignee.Status.RETURNED,
        ):
            raise ValidationError({'status': 'Bu holatda bajarilish foizini yangilab bo‘lmaydi.'})

        old_status = assignment.status
        assignment.status = TaskAssignee.Status.IN_PROGRESS
        assignment.progress = serializer.validated_data['progress']
        assignment.save(update_fields=('status', 'progress'))
        task.status = Task.Status.IN_PROGRESS
        task.save(update_fields=('status', 'updated_at'))
        TaskHistory.objects.create(
            task=task, assignee=assignment, actor=request.user,
            event='progress_updated', from_status=old_status,
            to_status=assignment.status,
            comment=serializer.validated_data.get('comment', '')
        )
        task.refresh_from_db()
        task._prefetched_objects_cache = {}
        return Response(TaskReadSerializer(task, context=self.get_serializer_context()).data)


from django.db.models import Q


def models_q_creator_or_assignee(visible_ids):
    return Q(creator_id__in=visible_ids) | Q(assignees__user_id__in=visible_ids)
