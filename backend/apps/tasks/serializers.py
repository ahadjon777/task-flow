from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers

from .models import (DeadlineExtensionRequest, Task, TaskAssignee, TaskAttachment, TaskHistory)

User = get_user_model()


class TaskAssigneeSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    user_username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = TaskAssignee
        fields = ('id', 'user', 'user_name', 'user_username', 'assigned_by',
                  'status', 'progress', 'assigned_at', 'accepted_at', 'submitted_at')
        read_only_fields = fields


class TaskHistorySerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source='actor.get_full_name', read_only=True)

    class Meta:
        model = TaskHistory
        fields = ('id', 'assignee', 'actor', 'actor_name', 'event',
                  'from_status', 'to_status', 'comment', 'created_at')
        read_only_fields = fields


class TaskReadSerializer(serializers.ModelSerializer):
    creator_name = serializers.CharField(source='creator.get_full_name', read_only=True)
    assignees = TaskAssigneeSerializer(many=True, read_only=True)
    history = TaskHistorySerializer(many=True, read_only=True)
    is_overdue = serializers.SerializerMethodField()
    parent_task_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Task
        fields = ('id', 'title', 'description', 'creator', 'creator_name', 'parent_task_id',
                  'priority', 'status', 'starts_at', 'due_at', 'is_overdue', 'assignees',
                  'history', 'created_at', 'updated_at')
        read_only_fields = fields

    def get_is_overdue(self, obj):
        return obj.due_at < timezone.now() and obj.status not in (
            Task.Status.APPROVED, Task.Status.CANCELLED
        )


class TaskCreateSerializer(serializers.ModelSerializer):
    parent_task_id = serializers.IntegerField(required=False, min_value=1, write_only=True)
    assignee_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1), write_only=True, allow_empty=False
    )

    class Meta:
        model = Task
        fields = ('id', 'title', 'description', 'priority', 'starts_at', 'due_at',
                  'parent_task_id', 'assignee_ids')
        read_only_fields = ('id',)

    def validate(self, attrs):
        creator = self.context['request'].user
        due_at = attrs.get('due_at')
        starts_at = attrs.get('starts_at')
        if starts_at and due_at and due_at <= starts_at:
            raise serializers.ValidationError({'due_at': 'Muddat boshlanish vaqtidan keyin bo‘lishi kerak.'})
        if due_at and due_at <= timezone.now():
            raise serializers.ValidationError({'due_at': 'Topshiriq muddati kelajakdagi vaqt bo‘lishi kerak.'})

        ids = attrs.get('assignee_ids', [])
        if len(ids) != len(set(ids)):
            raise serializers.ValidationError({'assignee_ids': 'Bir xodimni takroran biriktirib bo‘lmaydi.'})
        users = list(User.objects.filter(id__in=ids, is_active=True))
        if len(users) != len(ids):
            raise serializers.ValidationError({'assignee_ids': 'Xodimlardan biri topilmadi yoki faol emas.'})

        if not (creator.is_staff or creator.is_superuser or creator.role == User.Role.ADMIN):
            direct_ids = set(User.objects.filter(manager=creator, is_active=True).values_list('id', flat=True))
            if set(ids) - direct_ids:
                raise serializers.ValidationError({
                    'assignee_ids': 'Faqat bevosita bo‘ysunuvchi faol xodimlarga topshiriq berish mumkin.'
                })

        parent_id = attrs.get('parent_task_id')
        parent_task = None
        if parent_id is not None:
            try:
                parent_task = Task.objects.get(pk=parent_id)
            except Task.DoesNotExist:
                raise serializers.ValidationError({'parent_task_id': 'Yuqori topshiriq topilmadi.'})
            parent_assignment = parent_task.assignees.filter(user=creator).first()
            if not parent_assignment:
                raise serializers.ValidationError({'parent_task_id': 'Siz bu topshiriqning ijrochisi emassiz.'})
            if parent_assignment.status not in (
                TaskAssignee.Status.ACCEPTED,
                TaskAssignee.Status.IN_PROGRESS,
                TaskAssignee.Status.RETURNED,
            ):
                raise serializers.ValidationError({
                    'parent_task_id': 'Avval yuqori topshiriqni qabul qiling va ishni boshlang.'
                })
            if parent_task.status in (Task.Status.APPROVED, Task.Status.CANCELLED):
                raise serializers.ValidationError({
                    'parent_task_id': 'Yakunlangan topshiriqqa yangi topshiriq biriktirib bo‘lmaydi.'
                })
            if due_at and due_at > parent_task.due_at:
                raise serializers.ValidationError({
                    'due_at': 'Quyi topshiriq muddati yuqori topshiriq muddatidan oshmasligi kerak.'
                })

        attrs['_parent_task'] = parent_task
        attrs['_assignees'] = users
        return attrs

    def create(self, validated_data):
        users = validated_data.pop('_assignees')
        parent_task = validated_data.pop('_parent_task')
        validated_data.pop('assignee_ids')
        validated_data.pop('parent_task_id', None)
        creator = self.context['request'].user
        task = Task.objects.create(creator=creator, parent_task=parent_task, **validated_data)
        TaskAssignee.objects.bulk_create([
            TaskAssignee(task=task, user=user, assigned_by=creator)
            for user in users
        ])
        TaskHistory.objects.create(
            task=task, actor=creator, event='task_created',
            to_status=Task.Status.ASSIGNED,
            comment=f'{len(users)} nafar ijrochiga biriktirildi.'
        )
        return task


class TaskActionSerializer(serializers.Serializer):
    comment = serializers.CharField(required=False, allow_blank=True, max_length=5000)


class TaskProgressSerializer(serializers.Serializer):
    progress = serializers.IntegerField(min_value=1, max_value=99)
    comment = serializers.CharField(required=False, allow_blank=True, max_length=5000)


class TaskReviewSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=('approved', 'returned'))
    comment = serializers.CharField(required=False, allow_blank=True, max_length=5000)

    def validate(self, attrs):
        if attrs['decision'] == 'returned' and not attrs.get('comment', '').strip():
            raise serializers.ValidationError({'comment': 'Qaytarish sababini yozish shart.'})
        return attrs



class TaskAttachmentSerializer(serializers.ModelSerializer):
    file = serializers.FileField(write_only=True)
    download_url = serializers.SerializerMethodField()
    uploaded_by_name = serializers.CharField(source='uploaded_by.get_full_name', read_only=True)

    class Meta:
        model = TaskAttachment
        fields = ('id', 'file', 'download_url', 'original_name', 'file_size', 'uploaded_by',
                  'uploaded_by_name', 'created_at')
        read_only_fields = ('id', 'download_url', 'original_name', 'file_size', 'uploaded_by',
                            'uploaded_by_name', 'created_at')

    def get_download_url(self, obj):
        return f'/api/tasks/{obj.task_id}/attachments/{obj.id}/download/'

    def validate_file(self, value):
        import os
        allowed = {'.pdf', '.doc', '.docx', '.xls', '.xlsx', '.png', '.jpg',
                   '.jpeg', '.txt', '.csv'}
        extension = os.path.splitext(value.name)[1].lower()
        if extension not in allowed:
            raise serializers.ValidationError('Bu fayl formati ruxsat etilmagan.')
        if value.size > 20 * 1024 * 1024:
            raise serializers.ValidationError('Fayl hajmi 20 MB dan oshmasligi kerak.')
        return value

    def create(self, validated_data):
        uploaded = validated_data['file']
        validated_data['original_name'] = uploaded.name[:255]
        validated_data['file_size'] = uploaded.size
        validated_data['uploaded_by'] = self.context['request'].user
        return super().create(validated_data)


class DeadlineExtensionRequestSerializer(serializers.ModelSerializer):
    requested_by_name = serializers.CharField(source='requested_by.get_full_name', read_only=True)
    reviewed_by_name = serializers.CharField(source='reviewed_by.get_full_name', read_only=True)

    class Meta:
        model = DeadlineExtensionRequest
        fields = ('id', 'requested_by', 'requested_by_name', 'current_due_at',
                  'requested_due_at', 'reason', 'status', 'reviewed_by',
                  'reviewed_by_name', 'reviewed_at', 'review_comment', 'created_at')
        read_only_fields = ('id', 'requested_by', 'requested_by_name', 'current_due_at',
                            'status', 'reviewed_by', 'reviewed_by_name',
                            'reviewed_at', 'review_comment', 'created_at')

    def validate(self, attrs):
        task = self.context['task']
        if attrs['requested_due_at'] <= timezone.now():
            raise serializers.ValidationError({'requested_due_at': 'Yangi muddat kelajakdagi vaqt bo‘lishi kerak.'})
        if attrs['requested_due_at'] <= task.due_at:
            raise serializers.ValidationError({
                'requested_due_at': 'Yangi muddat amaldagi muddatdan keyin bo‘lishi kerak.'
            })
        if not attrs.get('reason', '').strip():
            raise serializers.ValidationError({'reason': 'Uzaytirish sababini yozish shart.'})
        if task.deadline_requests.filter(status=DeadlineExtensionRequest.Status.PENDING).exists():
            raise serializers.ValidationError('Bu topshiriq bo‘yicha ko‘rib chiqilmagan so‘rov mavjud.')
        return attrs

    def create(self, validated_data):
        task = self.context['task']
        return DeadlineExtensionRequest.objects.create(
            task=task, requested_by=self.context['request'].user,
            current_due_at=task.due_at, **validated_data
        )


class DeadlineReviewSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=('approved', 'rejected'))
    comment = serializers.CharField(required=False, allow_blank=True, max_length=5000)
