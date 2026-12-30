from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers

from .models import Task, TaskAssignee, TaskHistory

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
