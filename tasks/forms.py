from django import forms
from django.contrib.auth.models import User

from .models import Attachment, Comment, Project, ProjectMembership, Sprint, Task


DATE_INPUT = {"type": "date"}


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ["name", "description", "start_date", "end_date", "status"]
        widgets = {
            "start_date": forms.DateInput(attrs=DATE_INPUT),
            "end_date": forms.DateInput(attrs=DATE_INPUT),
        }


class ProjectMembershipForm(forms.ModelForm):
    user = forms.ModelChoiceField(queryset=User.objects.none())

    class Meta:
        model = ProjectMembership
        fields = ["user", "role"]

    def __init__(self, *args, project=None, **kwargs):
        super().__init__(*args, **kwargs)
        used_ids = project.memberships.values_list("user_id", flat=True) if project else []
        self.fields["user"].queryset = User.objects.exclude(id__in=used_ids).order_by("username")


class SprintForm(forms.ModelForm):
    class Meta:
        model = Sprint
        fields = ["name", "goal", "start_date", "end_date"]
        widgets = {
            "start_date": forms.DateInput(attrs=DATE_INPUT),
            "end_date": forms.DateInput(attrs=DATE_INPUT),
        }


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = [
            "project",
            "sprint",
            "title",
            "description",
            "task_type",
            "priority",
            "status",
            "assignee",
            "reviewers",
            "dependencies",
            "start_date",
            "due_date",
            "estimated_hours",
        ]
        widgets = {
            "start_date": forms.DateInput(attrs=DATE_INPUT),
            "due_date": forms.DateInput(attrs=DATE_INPUT),
            "reviewers": forms.CheckboxSelectMultiple(),
            "dependencies": forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, user=None, project=None, **kwargs):
        super().__init__(*args, **kwargs)
        projects = Project.objects.all()
        if user and not user.is_superuser:
            projects = Project.objects.filter(memberships__user=user).distinct()
        self.fields["project"].queryset = projects

        selected_project = project or self.instance.project if self.instance.pk else project
        if not selected_project and projects.count() == 1:
            selected_project = projects.first()

        if selected_project:
            member_users = User.objects.filter(project_memberships__project=selected_project).distinct()
            self.fields["project"].initial = selected_project
            self.fields["assignee"].queryset = member_users
            self.fields["reviewers"].queryset = member_users
            self.fields["sprint"].queryset = selected_project.sprints.all()
            task_queryset = selected_project.tasks.exclude(pk=self.instance.pk)
            self.fields["dependencies"].queryset = task_queryset
        else:
            self.fields["assignee"].queryset = User.objects.none()
            self.fields["reviewers"].queryset = User.objects.none()
            self.fields["sprint"].queryset = Sprint.objects.none()
            self.fields["dependencies"].queryset = Task.objects.none()


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["body"]
        widgets = {"body": forms.Textarea(attrs={"rows": 3})}


class AttachmentForm(forms.ModelForm):
    class Meta:
        model = Attachment
        fields = ["file"]
