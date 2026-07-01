from django.db.models import Q
from rest_framework import permissions, viewsets

from .models import Notification, Project, Sprint, Task
from .serializers import NotificationSerializer, ProjectSerializer, SprintSerializer, TaskSerializer


class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class = ProjectSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "manager"]
    search_fields = ["name", "description"]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or getattr(getattr(user, "profile", None), "role", "") == "administrator":
            return Project.objects.all()
        return Project.objects.filter(Q(manager=user) | Q(memberships__user=user)).distinct()

    def perform_create(self, serializer):
        serializer.save(manager=self.request.user)


class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["status", "priority", "assignee", "sprint", "project"]
    search_fields = ["title", "description", "project__name", "assignee__username"]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or getattr(getattr(user, "profile", None), "role", "") == "administrator":
            return Task.objects.all()
        return Task.objects.filter(Q(project__manager=user) | Q(project__memberships__user=user)).distinct()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class SprintViewSet(viewsets.ModelViewSet):
    serializer_class = SprintSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["project"]

    def get_queryset(self):
        user = self.request.user
        return Sprint.objects.filter(Q(project__manager=user) | Q(project__memberships__user=user)).distinct()


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)
