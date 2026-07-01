# Task Scheduling and Project Management System

This Django project implements the Task Scheduling and Project Management System described in the project statement: user authentication, role-based access, profiles, projects, task scheduling, Kanban, sprints, comments, attachments, notifications, search, reports, dashboards, DRF APIs, JWT, Celery/Redis configuration, and PostgreSQL support.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

By default the project runs with SQLite for local development. To use PostgreSQL, edit `.env`:

```env
DATABASE_ENGINE=postgresql
POSTGRES_DB=task_management
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
```

## Run

```powershell
python manage.py migrate
python manage.py runserver
```

Open `http://127.0.0.1:8000`.

## Main Routes

- `/accounts/register/`
- `/accounts/login/`
- `/accounts/profile/`
- `/projects/`
- `/calendar/`
- `/search/`
- `/reports/`
- `/api/projects/`
- `/api/tasks/`
- `/api/token/`

## Background Jobs

Celery and Redis are configured through:

```env
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```
