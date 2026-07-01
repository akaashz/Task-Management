from rest_framework import serializers

from .models import Notification, Project, Sprint, Task


class ProjectSerializer(serializers.ModelSerializer):
    completion_percentage = serializers.IntegerField(read_only=True)

    class Meta:
        model = Project
        fields = "__all__"
        read_only_fields = ["manager", "created_at", "updated_at"]


class SprintSerializer(serializers.ModelSerializer):
    progress = serializers.IntegerField(read_only=True)

    class Meta:
        model = Sprint
        fields = "__all__"


class TaskSerializer(serializers.ModelSerializer):
    can_start = serializers.BooleanField(read_only=True)
    progress_duration = serializers.IntegerField(read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = Task
        fields = "__all__"
        read_only_fields = ["created_by", "created_at", "updated_at"]


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = "__all__"
        read_only_fields = ["user", "created_at"]
