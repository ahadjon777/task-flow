from django.contrib.auth import get_user_model
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .permissions import IsAdministrator, is_administrator
from .serializers import (
    AdminSetPasswordSerializer,
    ChangePasswordSerializer,
    TaskFlowTokenObtainPairSerializer,
    UserCreateSerializer,
    UserSummarySerializer,
    UserUpdateSerializer,
)

User = get_user_model()


class TaskFlowTokenObtainPairView(TokenObtainPairView):
    serializer_class = TaskFlowTokenObtainPairSerializer
    permission_classes = (AllowAny,)


class CurrentUserView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSummarySerializer
    permission_classes = (IsAuthenticated,)

    def get_object(self):
        return self.request.user

    def get_serializer_class(self):
        # Foydalanuvchi o‘z profilida faqat oddiy aloqa ma’lumotlarini o‘zgartira oladi.
        if self.request.method in ('PUT', 'PATCH'):
            return CurrentUserUpdateSerializer
        return UserSummarySerializer


class CurrentUserUpdateSerializer(UserSummarySerializer):
    class Meta(UserSummarySerializer.Meta):
        fields = ('first_name', 'last_name', 'email', 'phone', 'position')
        read_only_fields = ()


class ChangePasswordView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data['new_password'])
        request.user.save(update_fields=['password'])
        return Response({'detail': 'Parol muvaffaqiyatli o‘zgartirildi.'}, status=status.HTTP_200_OK)


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.select_related('manager').all()
    permission_classes = (IsAuthenticated, IsAdministratorOrReadOnly)

    def get_queryset(self):
        user = self.request.user
        base = User.objects.select_related('manager').all()
        if is_administrator(user):
            return base

        # Rahbar va yordamchi faqat o‘z bo‘ysunuvchilari zanjirini ko‘radi.
        if user.role in (User.Role.LEADER, User.Role.LEADER_ASSISTANT):
            visible_ids = {user.pk}
            frontier = {user.pk}
            while frontier:
                child_ids = set(base.filter(manager_id__in=frontier).values_list('id', flat=True))
                child_ids -= visible_ids
                visible_ids.update(child_ids)
                frontier = child_ids
            return base.filter(id__in=visible_ids)

        return base.filter(pk=user.pk)

    def get_serializer_class(self):
        if self.action == 'create':
            return UserCreateSerializer
        if self.action in ('update', 'partial_update'):
            return UserUpdateSerializer
        return UserSummarySerializer

    def get_permissions(self):
        if self.action in ('create', 'update', 'partial_update', 'destroy', 'set_password'):
            return (IsAdministrator(),)
        return (IsAuthenticated(),)

    @action(detail=True, methods=('post',), url_path='set-password')
    def set_password(self, request, pk=None):
        target_user = self.get_object()
        serializer = AdminSetPasswordSerializer(data=request.data, instance=target_user)
        serializer.is_valid(raise_exception=True)
        target_user.set_password(serializer.validated_data['new_password'])
        target_user.save(update_fields=['password'])
        return Response({'detail': 'Foydalanuvchi paroli yangilandi.'}, status=status.HTTP_200_OK)

