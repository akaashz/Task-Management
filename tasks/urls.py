from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import api, views


app_name = "tasks"

router = DefaultRouter()
router.register("projects", api.ProjectViewSet, basename="api-project")
router.register("tasks", api.TaskViewSet, basename="api-task")
router.register("sprints", api.SprintViewSet, basename="api-sprint")
router.register("notifications", api.NotificationViewSet, basename="api-notification")

urlpatterns = [
    path("", views.dashboard, name="list"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("projects/", views.project_list, name="project_list"),
    path("projects/new/", views.project_create, name="project_create"),
    path("projects/<int:pk>/", views.project_detail, name="project_detail"),
    path("projects/<int:pk>/edit/", views.project_update, name="project_update"),
    path("projects/<int:pk>/team/add/", views.membership_add, name="membership_add"),
    path("projects/<int:pk>/team/<int:membership_id>/delete/", views.membership_delete, name="membership_delete"),
    path("projects/<int:project_id>/sprints/new/", views.sprint_create, name="sprint_create"),
    path("projects/<int:pk>/kanban/", views.kanban, name="kanban"),
    path("projects/<int:pk>/gantt/", views.gantt_view, name="gantt"),
    path("sprints/<int:pk>/", views.sprint_detail, name="sprint_detail"),
    path("tasks/new/", views.task_create, name="create"),
    path("tasks/<int:pk>/", views.task_detail, name="task_detail"),
    path("tasks/<int:pk>/edit/", views.task_update, name="update"),
    path("tasks/<int:pk>/delete/", views.task_delete, name="delete"),
    path("tasks/<int:pk>/status/", views.task_status_update, name="task_status_update"),
    path("tasks/<int:pk>/comments/", views.add_comment, name="add_comment"),
    path("tasks/<int:pk>/attachments/", views.add_attachment, name="add_attachment"),
    path("attachments/<int:pk>/delete/", views.attachment_delete, name="attachment_delete"),
    path("calendar/", views.calendar_view, name="calendar"),
    path("search/", views.search, name="search"),
    path("reports/", views.reports, name="reports"),
    path("notifications/", views.notifications, name="notifications"),
    path("api/", include(router.urls)),
]
