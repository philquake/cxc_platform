"""The admin menu grouped by job instead of by Django app."""
from django.contrib import admin
from django.contrib.admin.apps import AdminConfig

# (group, [(model, label override, query string)]); anything not listed falls into System.
GROUPS = [
    ("Review", [
        ("progress.QuizAnswer", "Marking", "?marking=pending"),
        ("questions.QuestionReport", "Student reports", "?resolved__exact=0"),
    ]),
    ("Content", [
        ("subjects.Subject", None, ""),
        ("subjects.Topic", None, ""),
        ("lessons.Lesson", None, ""),
        ("questions.Question", None, ""),
        ("quizzes.Quiz", "Quizzes", ""),
    ]),
    ("Students", [
        ("auth.User", None, ""),
        ("accounts.Profile", None, ""),
        ("progress.QuizAttempt", None, ""),
        ("progress.LessonProgress", "Lesson progress", ""),
        ("progress.StudyPlan", None, ""),
        ("progress.UserProgress", "XP and streaks", ""),
    ]),
]


def _group(name, models):
    # "#..." never matches a request path, so Django's current-app highlight stays off the group heading.
    return {"name": name, "app_label": name.lower(), "app_url": f"#{name.lower()}", "has_module_perms": True, "models": models}


class CompileAdminSite(admin.AdminSite):
    def get_app_list(self, request, app_label=None):
        apps = super().get_app_list(request, app_label)
        if app_label:
            return apps
        # super() has already dropped every model this user may not see.
        found = {f"{app['app_label']}.{model['object_name']}": model for app in apps for model in app["models"]}
        groups = []
        for name, entries in GROUPS:
            models = []
            for key, label, query in entries:
                model = found.pop(key, None)
                if not model:
                    continue
                if label:
                    model = {**model, "name": label}
                if query and model["admin_url"]:
                    # A filtered list is a queue to work through, so it has no Add link.
                    model = {**model, "admin_url": model["admin_url"] + query, "add_url": None}
                models.append(model)
                question = model if key == "questions.Question" else None
                if question and question["admin_url"]:
                    models.append({
                        **question, "name": "Flagged questions", "object_name": "FlaggedQuestion", "add_url": None,
                        "admin_url": question["admin_url"] + "?quality=flagged&is_active__exact=1",
                    })
            if models:
                groups.append(_group(name, models))
        if found:
            groups.append(_group("System", sorted(found.values(), key=lambda m: str(m["name"]))))
        return groups


class CompileAdminConfig(AdminConfig):
    default_site = "config.admin_site.CompileAdminSite"
