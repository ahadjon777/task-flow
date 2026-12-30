from django.contrib.auth import get_user_model
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

User = get_user_model()


class TaskFlowTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['role'] = user.role
        token['username'] = user.username
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        user = self.user
        data['user'] = UserSummarySerializer(user).data
        return data


class UserSummarySerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    manager_name = serializers.CharField(source='manager.get_full_name', read_only=True)

    class Meta:
        model = User
        fields = ('id', 'username', 'first_name', 'last_name', 'full_name', 'role',
                  'position', 'phone', 'manager', 'manager_name', 'is_active')

    def get_full_name(self, obj):
        return obj.get_full_name().strip() or obj.username


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ('id', 'username', 'password', 'first_name', 'last_name', 'email',
                  'role', 'manager', 'position', 'phone', 'is_active')
        read_only_fields = ('id',)

    def validate_manager(self, manager):
        if manager and manager.role == User.Role.EMPLOYEE:
            raise serializers.ValidationError('Xodim boshqa xodimga rahbar bo‘la olmaydi.')
        return manager

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'role', 'manager',
                  'position', 'phone', 'is_active')

    def validate_manager(self, manager):
        instance = self.instance
        if manager and instance and manager.pk == instance.pk:
            raise serializers.ValidationError('Foydalanuvchi o‘ziga rahbar bo‘la olmaydi.')
        if manager and manager.role == User.Role.EMPLOYEE:
            raise serializers.ValidationError('Xodim boshqa xodimga rahbar bo‘la olmaydi.')
        if manager and instance:
            current = manager
            visited = set()
            while current is not None and current.pk not in visited:
                if current.pk == instance.pk:
                    raise serializers.ValidationError('Tashkiliy tuzilmada sikl hosil qilish mumkin emas.')
                visited.add(current.pk)
                current = current.manager
        return manager


class ChangePasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        from django.contrib.auth.password_validation import validate_password
        validate_password(value, self.context['request'].user)
        return value


class AdminSetPasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        from django.contrib.auth.password_validation import validate_password
        validate_password(value, self.instance)
        return value
