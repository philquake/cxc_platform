from collections import Counter
from datetime import timedelta

from django import template
from django.contrib.auth import get_user_model
from django.db.models import Count, Min, Q, Sum
from django.db.models.functions import TruncDate
from django.urls import reverse
from django.utils import timezone
from django.utils.timesince import timesince

from apps.lessons.models import Lesson
from apps.progress.models import QuizAnswer, QuizAttempt, UserProgress
from apps.questions.admin import MIN_FLAG_RESPONSES, flagged_by_accuracy, without_correct_answer
from apps.questions.models import DIFFICULTY_CHOICES, Question, QuestionReport
from apps.quizzes.services import DEFAULT_COUNTS, FORMATS_BY_DIFFICULTY, MIN_DRAW

register = template.Library()

CHART_DAYS = 14


@register.simple_tag(takes_context=True)
def admin_dashboard(context):
    """Stats for the admin index. Each block is gated on the matching view permission."""
    user = context["request"].user
    today = timezone.localdate()
    week_ago = timezone.now() - timedelta(days=7)
    todo, stats, attention, recent_attempts, chart = [], [], [], [], None
    flagged = no_correct = None

    if user.has_perm("progress.change_quizanswer"):
        pending = QuizAnswer.objects.filter(marks_awarded__isnull=True).aggregate(
            n=Count("id"), oldest=Min("attempt__completed_at")
        )
        todo.append({
            "label": "Awaiting marking",
            "value": pending["n"],
            "hint": f"Oldest has waited {timesince(pending['oldest'], depth=1)}" if pending["oldest"] else "All answers marked",
            "tone": "warning",
            "url": reverse("admin:progress_quizanswer_changelist") + "?marking=pending",
        })

    if user.has_perm("questions.view_questionreport"):
        reports = QuestionReport.objects.filter(resolved=False).count()
        todo.append({
            "label": "Student reports",
            "value": reports,
            "hint": "Unresolved question reports" if reports else "No open reports",
            "tone": "destructive",
            "url": reverse("admin:questions_questionreport_changelist") + "?resolved__exact=0",
        })

    if user.has_perm("auth.view_user"):
        # Active only: unverified signups (often bots) stay inactive until they confirm their email.
        students = get_user_model().objects.filter(is_staff=False, is_active=True)
        active = UserProgress.objects.filter(last_activity_date__gte=today - timedelta(days=6)).count()
        stats.append({
            "label": "Students",
            "value": students.count(),
            "hint": f"{active} active this week",
            "url": reverse("admin:auth_user_changelist"),
        })

    if user.has_perm("lessons.view_lesson"):
        lessons = Lesson.objects.all()
        stats.append({
            "label": "Published lessons",
            "value": lessons.filter(is_active=True).count(),
            "hint": f"{lessons.filter(is_active=False).count()} drafts / inactive",
            "url": reverse("admin:lessons_lesson_changelist"),
        })

    if user.has_perm("questions.view_question"):
        active = Question.objects.filter(is_active=True)
        answered = active.annotate(
            total=Count("attempt_answers", filter=Q(attempt_answers__marks_awarded__isnull=False)),
            correct=Count("attempt_answers", filter=Q(attempt_answers__is_correct=True)),
        )
        flagged = flagged_by_accuracy(answered, "total", "correct")
        no_correct = without_correct_answer(active)
        changelist = reverse("admin:questions_question_changelist")
        broken = no_correct.count()
        todo.append({
            "label": "Broken questions",
            "value": broken,
            "hint": "No correct answer set" if broken else "Every choice question has an answer",
            "tone": "destructive",
            "url": changelist + "?gap=answer&is_active__exact=1",
        })
        stats.append({
            "label": "Active questions",
            "value": active.count(),
            "hint": f"{flagged.count()} flagged for review",
            "url": changelist,
        })
        for question in flagged.order_by("-total")[:5]:
            low = question.correct < question.total * 0.2
            attention.append({
                "title": question.text,
                "detail": f"{question.correct * 100 / question.total:.0f}% correct across {question.total} responses",
                "badge": "Too hard" if low else "Too easy",
                "tone": "destructive" if low else "warning",
                "url": reverse("admin:questions_question_change", args=[question.pk]),
            })

    if user.has_perm("progress.view_quizattempt"):
        completed = QuizAttempt.objects.filter(completed_at__isnull=False)
        week = completed.filter(completed_at__gte=week_ago, awaiting_review=False).aggregate(
            n=Count("id"), score=Sum("score"), total=Sum("total_marks")
        )
        stats.append({
            "label": "Quiz attempts (7d)",
            "value": week["n"],
            "hint": f"{week['score'] * 100 / week['total']:.0f}% average score" if week["total"] else "No attempts yet",
            "url": reverse("admin:progress_quizattempt_changelist"),
        })
        recent_attempts = list(completed.select_related("user", "quiz").order_by("-completed_at")[:6])

        start = today - timedelta(days=CHART_DAYS - 1)
        per_day = dict(
            completed.filter(completed_at__date__gte=start)
            .annotate(day=TruncDate("completed_at"))
            .values_list("day")
            .annotate(n=Count("id"))
        )
        peak = max(per_day.values(), default=0)
        days = []
        for offset in range(CHART_DAYS):
            day = start + timedelta(days=offset)
            n = per_day.get(day, 0)
            days.append({"day": day, "count": n, "pct": round(n * 100 / peak) if peak else 0})
        chart = {"days": days, "peak": peak, "total": sum(per_day.values())}

    def links(*rows):
        return [{"label": label, "url": reverse(url_name)} for perm, label, url_name in rows if user.has_perm(perm)]

    content_map = None
    if user.has_perm("lessons.view_lesson") and user.has_perm("questions.view_question"):
        content_map = _content_map(user, flagged, no_correct)

    return {
        "todo": todo,
        "stats": stats,
        "attention": attention,
        "min_responses": MIN_FLAG_RESPONSES,
        "recent_attempts": recent_attempts,
        "chart": chart,
        "content_map": content_map,
        "quick_actions": links(
            ("lessons.add_lesson", "Upload notes", "admin:lessons_lesson_import"),
            ("questions.add_question", "Import questions", "admin:questions_question_import"),
            ("subjects.change_subject", "Generate mock exam", "admin:subjects_subject_changelist"),
        ),
        "new_actions": links(
            ("lessons.add_lesson", "New lesson", "admin:lessons_lesson_add"),
            ("questions.add_question", "New question", "admin:questions_question_add"),
            ("quizzes.add_quiz", "New quiz", "admin:quizzes_quiz_add"),
        ),
    }


def _content_map(user, flagged, no_correct):
    """Subjects > units > lessons with each level's question bank. A fixed number of queries for the whole site."""
    pools = Counter()
    rows = Question.objects.filter(is_active=True).values("lesson_id", "topic_id", "difficulty", "format")
    for row in rows.annotate(n=Count("id")).order_by():
        if row["format"] in FORMATS_BY_DIFFICULTY.get(row["difficulty"], ()):
            pools[row["lesson_id"], row["topic_id"], row["difficulty"]] += row["n"]
    # A quiz draws from one topic+lesson, so a lesson's bank is its largest topic pool.
    # shortcut: ignores pathway-tagged quizzes, whose pools can be smaller.
    bank = Counter()
    for (lesson_id, _, difficulty), n in pools.items():
        bank[lesson_id, difficulty] = max(bank[lesson_id, difficulty], n)

    def per_lesson(queryset, field):
        return dict(queryset.values_list(field).annotate(n=Count("id")).order_by())

    marking, reports, scores = {}, {}, {}
    if user.has_perm("progress.change_quizanswer"):
        marking = per_lesson(QuizAnswer.objects.filter(marks_awarded__isnull=True), "question__lesson")
    if user.has_perm("questions.view_questionreport"):
        reports = per_lesson(QuestionReport.objects.filter(resolved=False), "question__lesson")
    show_scores = user.has_perm("progress.view_quizattempt")
    if show_scores:
        totals = QuizAttempt.objects.filter(
            completed_at__isnull=False, awaiting_review=False, quiz__lesson__isnull=False
        ).values("quiz__lesson").annotate(score=Sum("score"), total=Sum("total_marks")).order_by()
        scores = {r["quiz__lesson"]: f"{r['score'] * 100 / r['total']:.0f}%" for r in totals if r["total"]}
    broken = Counter(no_correct.values_list("lesson_id", flat=True))
    accuracy_flags = Counter(flagged.values_list("lesson_id", flat=True))

    questions_url = reverse("admin:questions_question_changelist")
    subjects = {}
    lessons = Lesson.objects.select_related("subject").defer("content").order_by(
        "subject__name", "subject_id", "section_number", "lesson_number"
    )
    for lesson in lessons:
        subject = subjects.setdefault(
            lesson.subject_id, {"name": lesson.subject.name, "live": 0, "drafts": 0, "off": 0, "units": {}}
        )
        unit = subject["units"].setdefault(lesson.section_number, {"number": lesson.section_number, "title": "", "lessons": []})
        unit["title"] = unit["title"] or lesson.section_title
        subject["live" if lesson.is_active else "drafts"] += 1
        levels = []
        for difficulty, label in DIFFICULTY_CHOICES:
            n = bank[lesson.pk, difficulty]
            if n < MIN_DRAW:
                tone, note = "destructive", "off"
                subject["off"] += lesson.is_active
            elif n < DEFAULT_COUNTS[difficulty]:
                tone, note = "warning", "thin"
            else:
                tone, note = "success", ""
            levels.append({
                "label": label, "count": n, "tone": tone, "note": note,
                "url": f"{questions_url}?lesson={lesson.pk}&difficulty__exact={difficulty}&is_active__exact=1",
            })
        issues = []
        for counts, text, tone, url in (
            (broken, "broken", "destructive", f"{questions_url}?lesson={lesson.pk}&gap=answer&is_active__exact=1"),
            (reports, "reported", "destructive", reverse("admin:questions_questionreport_changelist") + "?resolved__exact=0"),
            (marking, "to mark", "warning", reverse("admin:progress_quizanswer_changelist") + "?marking=pending"),
            (accuracy_flags, "flagged", "warning", f"{questions_url}?lesson={lesson.pk}&quality=flagged&is_active__exact=1"),
        ):
            if counts.get(lesson.pk):
                issues.append({"text": f"{counts[lesson.pk]} {text}", "tone": tone, "url": url})
        unit["lessons"].append({
            "number": lesson.lesson_number,
            "title": lesson.title,
            "draft": not lesson.is_active,
            "url": reverse("admin:lessons_lesson_change", args=[lesson.pk]),
            "levels": levels,
            "score": scores.get(lesson.pk, "—"),
            "issues": issues,
        })
    return {"subjects": list(subjects.values()), "show_scores": show_scores, "sizes": DEFAULT_COUNTS, "min_draw": MIN_DRAW}
