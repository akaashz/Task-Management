from django.contrib import admin

from .models import ActivityLog, Attachment, Comment, Notification, Project, ProjectMembership, Sprint, Task


class ProjectMembershipInline(admin.TabularInline):
    model = ProjectMembership
    extra = 1


class TaskInline(admin.TabularInline):
    model = Task
    extra = 0
    fields = ["title", "assignee", "priority", "status", "due_date"]


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ["name", "manager", "status", "start_date", "end_date"]
    list_filter = ["status"]
    search_fields = ["name", "description"]
    inlines = [ProjectMembershipInline, TaskInline]


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ["title", "project", "assignee", "priority", "status", "due_date"]
    list_filter = ["status", "priority", "task_type"]
    search_fields = ["title", "description", "project__name", "assignee__username"]
    filter_horizontal = ["reviewers", "dependencies"]


admin.site.register(Sprint)
admin.site.register(Comment)
admin.site.register(Attachment)
admin.site.register(ActivityLog)
admin.site.register(Notification)
