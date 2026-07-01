from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db.models import Avg, Count, ExpressionWrapper, F, Q, fields
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .forms import AttachmentForm, CommentForm, ProjectForm, ProjectMembershipForm, SprintForm, TaskForm
from .models import ActivityLog, Attachment, Comment, Notification, Project, ProjectMembership, Sprint, Task


def _role(user):
    if user.is_superuser:
        return "administrator"
    return getattr(getattr(user, "profile", None), "role", "team_member")


def _can_manage_project(user, project=None):
    role = _role(user)
    if role in {"administrator", "project_manager"}:
        if project is None:
            return True
        return user.is_superuser or project.manager_id == user.id or project.memberships.filter(user=user, role=ProjectMembership.Role.PROJECT_MANAGER).exists()
    return False


def _project_queryset(user):
    if _role(user) == "administrator":
        return Project.objects.all()
    return Project.objects.filter(Q(manager=user) | Q(memberships__user=user)).distinct()


def _get_project(user, pk):
    project = get_object_or_404(Project, pk=pk)
    if not _project_queryset(user).filter(pk=project.pk).exists():
        raise Http404("Project not found")
    return project


def _log(actor, message, project=None, task=None):
    ActivityLog.objects.create(actor=actor, message=message, project=project, task=task)


def _notify(user, message, email=False):
    Notification.objects.create(user=user, message=message)
    if email and user.email:
        send_mail("Task Schedule Management", message, None, [user.email], fail_silently=True)


@login_required
def task_list(request):
    return dashboard(request)


@login_required
def dashboard(request):
    projects = _project_queryset(request.user).annotate(total_tasks=Count("tasks"))
    assigned_tasks = Task.objects.filter(assignee=request.user).select_related("project", "sprint")
    today = timezone.localdate()
    context = {
        "projects": projects[:8],
        "assigned_tasks": assigned_tasks.order_by("due_date")[:10],
        "upcoming_tasks": assigned_tasks.filter(due_date__gte=today).order_by("due_date")[:10],
        "recent_activity": ActivityLog.objects.filter(Q(project__in=projects) | Q(actor=request.user)).distinct()[:12],
        "notifications": request.user.notifications.filter(is_read=False)[:8],
        "role": _role(request.user),
        "stats": {
            "total_users": User.objects.count(),
            "active_projects": projects.filter(status=Project.Status.ACTIVE).count(),
            "completed_projects": projects.filter(status=Project.Status.COMPLETED).count(),
            "active_tasks": Task.objects.filter(project__in=projects).exclude(status=Task.Status.DONE).count(),
            "completed_tasks": Task.objects.filter(project__in=projects, status=Task.Status.DONE).count(),
            "deadline_alerts": assigned_tasks.exclude(status=Task.Status.DONE).filter(due_date__lte=today).count(),
        },
    }
    return render(request, "tasks/dashboard.html", context)


@login_required
def project_list(request):
    projects = _project_queryset(request.user).annotate(
        total_tasks=Count("tasks"),
        completed_tasks=Count("tasks", filter=Q(tasks__status=Task.Status.DONE)),
        pending_tasks=Count("tasks", filter=~Q(tasks__status=Task.Status.DONE)),
    )
    return render(request, "tasks/project_list.html", {"projects": projects})


@login_required
def project_create(request):
    if not _can_manage_project(request.user):
        return HttpResponseForbidden("Only administrators and project managers can create projects.")
    form = ProjectForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.manager = request.user
        project.save()
        ProjectMembership.objects.get_or_create(
            project=project,
            user=request.user,
            defaults={"role": ProjectMembership.Role.PROJECT_MANAGER},
        )
        _log(request.user, "Project created", project=project)
        messages.success(request, "Project created.")
        return redirect(project)
    return render(request, "tasks/project_form.html", {"form": form, "mode": "Create"})


@login_required
def project_update(request, pk):
    project = _get_project(request.user, pk)
    if not _can_manage_project(request.user, project):
        return HttpResponseForbidden("You do not have permission to update this project.")
    form = ProjectForm(request.POST or None, instance=project)
    if request.method == "POST" and form.is_valid():
        form.save()
        _log(request.user, "Project updated", project=project)
        messages.success(request, "Project updated.")
        return redirect(project)
    return render(request, "tasks/project_form.html", {"form": form, "mode": "Edit"})


@login_required
def project_detail(request, pk):
    project = _get_project(request.user, pk)
    tasks = project.tasks.select_related("assignee", "sprint").prefetch_related("reviewers")
    status_counts = {item["status"]: item["total"] for item in tasks.values("status").annotate(total=Count("id"))}
    total_tasks = tasks.count()
    completed_tasks = status_counts.get(Task.Status.DONE, 0)
    return render(
        request,
        "tasks/project_detail.html",
        {
            "project": project,
            "tasks": tasks,
            "status_counts": status_counts,
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "pending_tasks": total_tasks - completed_tasks,
            "memberships": project.memberships.select_related("user"),
            "sprints": project.sprints.all(),
            "can_manage": _can_manage_project(request.user, project),
        },
    )


@login_required
def membership_add(request, pk):
    project = _get_project(request.user, pk)
    if not _can_manage_project(request.user, project):
        return HttpResponseForbidden("You do not have permission to manage team members.")
    form = ProjectMembershipForm(request.POST or None, project=project)
    if request.method == "POST" and form.is_valid():
        membership = form.save(commit=False)
        membership.project = project
        membership.save()
        _log(request.user, f"{membership.user.username} added to team", project=project)
        _notify(membership.user, f"You were added to project {project.name}.", email=True)
        messages.success(request, "Team member added.")
        return redirect(project)
    return render(request, "tasks/membership_form.html", {"form": form, "project": project})


@login_required
def membership_delete(request, pk, membership_id):
    project = _get_project(request.user, pk)
    if not _can_manage_project(request.user, project):
        return HttpResponseForbidden("You do not have permission to manage team members.")
    membership = get_object_or_404(ProjectMembership, pk=membership_id, project=project)
    if request.method == "POST":
        username = membership.user.username
        membership.delete()
        _log(request.user, f"{username} removed from team", project=project)
        messages.success(request, "Team member removed.")
        return redirect(project)
    return render(request, "tasks/confirm_delete.html", {"object": membership, "cancel_url": project.get_absolute_url()})


@login_required
def task_create(request):
    project = None
    if request.GET.get("project"):
        project = _get_project(request.user, request.GET["project"])
    form = TaskForm(request.POST or None, user=request.user, project=project)
    if request.method == "POST" and form.is_valid():
        task = form.save(commit=False)
        if not _can_manage_project(request.user, task.project):
            return HttpResponseForbidden("Only managers can create tasks.")
        task.created_by = request.user
        if not task.can_start() and task.status == Task.Status.IN_PROGRESS:
            form.add_error("status", "A dependent task cannot begin until previous tasks are completed.")
        else:
            task.save()
            form.save_m2m()
            _log(request.user, "Task created", project=task.project, task=task)
            if task.assignee:
                _notify(task.assignee, f"You were assigned task {task.title}.", email=True)
            messages.success(request, "Task created.")
            return redirect("tasks:task_detail", task.pk)
    return render(request, "tasks/task_form.html", {"form": form, "mode": "Create"})


@login_required
def task_detail(request, pk):
    task = get_object_or_404(Task.objects.select_related("project", "assignee", "sprint"), pk=pk)
    _get_project(request.user, task.project_id)
    comment_form = CommentForm()
    attachment_form = AttachmentForm()
    return render(
        request,
        "tasks/task_detail.html",
        {
            "task": task,
            "comment_form": comment_form,
            "attachment_form": attachment_form,
            "can_manage": _can_manage_project(request.user, task.project),
        },
    )


@login_required
def task_update(request, pk):
    task = get_object_or_404(Task.objects.select_related("project"), pk=pk)
    _get_project(request.user, task.project_id)
    can_manage = _can_manage_project(request.user, task.project)
    if not (can_manage or task.assignee_id == request.user.id or task.reviewers.filter(id=request.user.id).exists()):
        return HttpResponseForbidden("You do not have permission to update this task.")
    form = TaskForm(request.POST or None, instance=task, user=request.user, project=task.project)
    if request.method == "POST" and form.is_valid():
        updated = form.save(commit=False)
        if not updated.can_start() and updated.status == Task.Status.IN_PROGRESS:
            form.add_error("status", "A dependent task cannot begin until previous tasks are completed.")
        else:
            updated.save()
            form.save_m2m()
            _log(request.user, "Task updated", project=updated.project, task=updated)
            if updated.assignee:
                _notify(updated.assignee, f"Task updated: {updated.title}.")
            messages.success(request, "Task updated.")
            return redirect("tasks:task_detail", updated.pk)
    return render(request, "tasks/task_form.html", {"form": form, "mode": "Edit"})


@login_required
def task_delete(request, pk):
    task = get_object_or_404(Task.objects.select_related("project"), pk=pk)
    _get_project(request.user, task.project_id)
    if not _can_manage_project(request.user, task.project):
        return HttpResponseForbidden("Only managers can delete tasks.")
    if request.method == "POST":
        project = task.project
        title = task.title
        task.delete()
        _log(request.user, f"Task deleted: {title}", project=project)
        messages.success(request, "Task deleted.")
        return redirect(project)
    return render(request, "tasks/confirm_delete.html", {"object": task, "cancel_url": reverse("tasks:task_detail", args=[task.pk])})


@login_required
def add_comment(request, pk):
    task = get_object_or_404(Task.objects.select_related("project"), pk=pk)
    _get_project(request.user, task.project_id)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.task = task
        comment.author = request.user
        comment.save()
        _log(request.user, "Comment added", project=task.project, task=task)
        for word in comment.body.split():
            if word.startswith("@"):
                username = word[1:].strip(".,:;")
                mentioned = User.objects.filter(username=username).first()
                if mentioned:
                    _notify(mentioned, f"You were mentioned on task {task.title}.")
        messages.success(request, "Comment added.")
    return redirect("tasks:task_detail", task.pk)


@login_required
def add_attachment(request, pk):
    task = get_object_or_404(Task.objects.select_related("project"), pk=pk)
    _get_project(request.user, task.project_id)
    form = AttachmentForm(request.POST, request.FILES)
    if form.is_valid():
        attachment = form.save(commit=False)
        attachment.task = task
        attachment.uploaded_by = request.user
        attachment.save()
        _log(request.user, "Attachment uploaded", project=task.project, task=task)
        messages.success(request, "Attachment uploaded.")
    return redirect("tasks:task_detail", task.pk)


@login_required
def attachment_delete(request, pk):
    attachment = get_object_or_404(Attachment.objects.select_related("task__project"), pk=pk)
    _get_project(request.user, attachment.task.project_id)
    if request.method == "POST":
        task_id = attachment.task_id
        attachment.delete()
        messages.success(request, "Attachment deleted.")
        return redirect("tasks:task_detail", task_id)
    return render(request, "tasks/confirm_delete.html", {"object": attachment, "cancel_url": reverse("tasks:task_detail", args=[attachment.task_id])})


@login_required
def kanban(request, pk):
    project = _get_project(request.user, pk)
    columns = {status: project.tasks.filter(status=status).select_related("assignee") for status, _ in Task.Status.choices}
    return render(request, "tasks/kanban.html", {"project": project, "columns": columns, "statuses": Task.Status.choices})


@login_required
def task_status_update(request, pk):
    task = get_object_or_404(Task.objects.select_related("project"), pk=pk)
    _get_project(request.user, task.project_id)
    if request.method == "POST":
        status = request.POST.get("status")
        if status in Task.Status.values:
            if status == Task.Status.IN_PROGRESS and not task.can_start():
                messages.error(request, "A dependent task cannot begin until previous tasks are completed.")
            else:
                task.status = status
                task.save(update_fields=["status", "updated_at"])
                _log(request.user, "Status updated", project=task.project, task=task)
                messages.success(request, "Task status updated.")
    next_url = request.POST.get("next")
    if next_url:
        return redirect(next_url)
    return redirect("tasks:kanban", task.project_id)


@login_required
def sprint_create(request, project_id):
    project = _get_project(request.user, project_id)
    if not _can_manage_project(request.user, project):
        return HttpResponseForbidden("Only managers can create sprints.")
    form = SprintForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        sprint = form.save(commit=False)
        sprint.project = project
        sprint.save()
        _log(request.user, "Sprint created", project=project)
        messages.success(request, "Sprint created.")
        return redirect(project)
    return render(request, "tasks/sprint_form.html", {"form": form, "project": project})


@login_required
def sprint_detail(request, pk):
    sprint = get_object_or_404(Sprint.objects.select_related("project"), pk=pk)
    _get_project(request.user, sprint.project_id)
    return render(request, "tasks/sprint_detail.html", {"sprint": sprint, "tasks": sprint.tasks.all()})


@login_required
def calendar_view(request):
    projects = _project_queryset(request.user)
    tasks = Task.objects.filter(project__in=projects).select_related("project", "assignee").order_by("due_date")
    return render(request, "tasks/calendar.html", {"tasks": tasks})


@login_required
def gantt_view(request, pk):
    project = _get_project(request.user, pk)
    return render(request, "tasks/gantt.html", {"project": project, "tasks": project.tasks.all()})


@login_required
def search(request):
    query = request.GET.get("q", "")
    projects = _project_queryset(request.user)
    tasks = Task.objects.filter(project__in=projects).select_related("project", "assignee")
    if query:
        tasks = tasks.filter(
            Q(title__icontains=query)
            | Q(project__name__icontains=query)
            | Q(assignee__username__icontains=query)
            | Q(priority__icontains=query)
        )
    for field in ["status", "priority", "assignee_id", "sprint_id"]:
        value = request.GET.get(field)
        if value:
            tasks = tasks.filter(**{field: value})
    if request.GET.get("due_date"):
        tasks = tasks.filter(due_date=request.GET["due_date"])
    return render(
        request,
        "tasks/search.html",
        {
            "tasks": tasks,
            "query": query,
            "statuses": Task.Status.choices,
            "priorities": Task.Priority.choices,
            "users": User.objects.filter(project_memberships__project__in=projects).distinct(),
            "sprints": Sprint.objects.filter(project__in=projects),
        },
    )


@login_required
def reports(request):
    projects = _project_queryset(request.user)
    duration = ExpressionWrapper(F("updated_at") - F("created_at"), output_field=fields.DurationField())
    tasks = Task.objects.filter(project__in=projects)
    context = {
        "project_reports": projects.annotate(total_tasks=Count("tasks"), completed_tasks=Count("tasks", filter=Q(tasks__status=Task.Status.DONE))),
        "tasks_completed": tasks.filter(status=Task.Status.DONE).count(),
        "average_completion_time": tasks.filter(status=Task.Status.DONE).annotate(duration=duration).aggregate(avg=Avg("duration"))["avg"],
        "overdue_tasks": tasks.exclude(status=Task.Status.DONE).filter(due_date__lt=timezone.localdate()).count(),
        "team_performance": User.objects.filter(assigned_tasks__project__in=projects).annotate(
            assigned_count=Count("assigned_tasks", filter=Q(assigned_tasks__project__in=projects)),
            completed_count=Count("assigned_tasks", filter=Q(assigned_tasks__project__in=projects, assigned_tasks__status=Task.Status.DONE)),
        ).distinct(),
    }
    return render(request, "tasks/reports.html", context)


@login_required
def notifications(request):
    if request.method == "POST":
        request.user.notifications.update(is_read=True)
        return redirect("tasks:notifications")
    return render(request, "tasks/notifications.html", {"notifications": request.user.notifications.all()})
