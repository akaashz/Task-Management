from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import redirect, render
from django.utils import timezone

from .forms import ProfileForm, RegistrationForm
from tasks.models import Task


def register(request):
    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Registration complete.")
            return redirect("tasks:list")
    else:
        form = RegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("accounts:profile")
    else:
        form = ProfileForm(instance=request.user)

    assigned_tasks = Task.objects.filter(assignee=request.user).select_related("project", "sprint")
    assigned_projects = (
        request.user.project_memberships.select_related("project")
        .annotate(task_count=Count("project__tasks"))
        .order_by("project__name")
    )
    productivity = {
        "assigned": assigned_tasks.count(),
        "completed": assigned_tasks.filter(status=Task.Status.DONE).count(),
        "overdue": assigned_tasks.filter(~Q(status=Task.Status.DONE), due_date__lt=timezone.localdate()).count(),
    }

    return render(
        request,
        "accounts/profile.html",
        {
            "form": form,
            "assigned_projects": assigned_projects,
            "assigned_tasks": assigned_tasks[:10],
            "productivity": productivity,
        },
    )
