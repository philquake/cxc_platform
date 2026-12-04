from django import forms
from django.contrib import admin
from django.db import transaction
from django.template.defaultfilters import linebreaksbr, pluralize
from django.utils.html import format_html
from django.utils.timesince import timesince

from .models import (
    FlashcardState,
    LessonProgress,
    QuizAttempt,
    QuizAnswer,
    StudyPlan,
    StudyPlanItem,
    TopicMasteryStat,
    UserProgress,
    XPTransaction,
)


@admin.register(UserProgress)
class UserProgressAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "total_xp",
        "current_streak",
        "longest_streak",
        "last_activity_date",
    )
    ordering = ("-total_xp",)
    search_fields = ("user__username",)


@admin.register(XPTransaction)
class XPTransactionAdmin(admin.ModelAdmin):
    list_display = ("user", "topic", "amount", "reason", "created_at")
    list_filter = ("topic", "reason")
    search_fields = ("user__username", "topic__name", "reason")


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "lesson",
        "completed",
        "completed_at",
        "updated_at",
    )
    list_filter = (
        "completed",
        "lesson__subject",
    )
    search_fields = (
        "user__username",
        "lesson__title",
    )


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "quiz",
        "score",
        "total_marks",
        "awaiting_review",
        "started_at",
        "completed_at",
    )
    list_filter = ("awaiting_review", "quiz")
    search_fields = (
        "user__username",
        "quiz__title",
    )


class AwaitingMarkingFilter(admin.SimpleListFilter):
    title = "marking"
    parameter_name = "marking"

    def lookups(self, request, model_admin):
        return [("pending", "Awaiting marking"), ("marked", "Marked")]

    def queryset(self, request, queryset):
        if self.value() == "pending":
            return queryset.filter(marks_awarded__isnull=True)
        if self.value() == "marked":
            return queryset.filter(marks_awarded__isnull=False)
        return queryset


@admin.register(QuizAnswer)
class QuizAnswerAdmin(admin.ModelAdmin):
    # Each row is drawn as a card (shadcn.css, "Marking cards"), so the marks box is never off screen.
    list_display = (
        "who",
        "question_and_marks",
        "student_answer",
        "marking_guide",
        "marks_awarded",
        "feedback",
    )
    list_editable = ("marks_awarded", "feedback")
    list_filter = (AwaitingMarkingFilter, "question__format", "attempt__quiz__subject", "is_correct")
    list_select_related = ("attempt__user", "attempt__quiz", "question", "selected_answer")
    search_fields = ("attempt__user__username", "question__text", "selected_text")
    readonly_fields = ("attempt", "question", "selected_answer", "selected_text", "is_correct")

    def has_add_permission(self, request):
        return False

    def get_ordering(self, request):
        # The queue is worked oldest first; other views keep the newest on top.
        if request.GET.get(AwaitingMarkingFilter.parameter_name) == "pending":
            return ("attempt__completed_at", "pk")
        return ("-pk",)

    def get_changelist_form(self, request, **kwargs):
        # The column headings are hidden in the card layout, so the inputs carry their own names.
        kwargs["widgets"] = {
            "marks_awarded": forms.NumberInput(attrs={"aria-label": "Marks awarded", "min": 0, "inputmode": "numeric"}),
            "feedback": forms.Textarea(attrs={"aria-label": "Feedback", "rows": 2, "placeholder": "Feedback (optional)"}),
        }
        return super().get_changelist_form(request, **kwargs)

    @admin.display(description="Attempt", ordering="attempt__completed_at")
    def who(self, obj):
        attempt = obj.attempt
        text = f"{attempt.user.get_username()} · {attempt.quiz.title}"
        if obj.marks_awarded is None and attempt.completed_at:
            text += f" · waiting {timesince(attempt.completed_at, depth=1)}"
        return text

    @admin.display(description="Question")
    def question_and_marks(self, obj):
        marks = obj.question.marks
        return format_html(
            "{} <span>({} mark{})</span>", linebreaksbr(obj.question.text, autoescape=True), marks, pluralize(marks)
        )

    @admin.display(description="Student answer")
    def student_answer(self, obj):
        return obj.selected_answer.text if obj.selected_answer else obj.selected_text or "No answer"

    @admin.display(description="Expected answer / mark scheme")
    def marking_guide(self, obj):
        expected = obj.question.expected_answer.replace("|", " / ")
        return format_html(
            "{}{}",
            format_html("Expected: <strong>{}</strong><br>", expected) if expected else "",
            linebreaksbr(obj.question.mark_scheme, autoescape=True),
        )

    def save_model(self, request, obj, form, change):
        from .views import finalize_attempt

        if obj.marks_awarded is not None:
            obj.is_correct = obj.marks_awarded == obj.question.marks
        with transaction.atomic():
            super().save_model(request, obj, form, change)
            # Lock the attempt so two markers finishing it at once can't both award XP.
            attempt = QuizAttempt.objects.select_for_update().get(pk=obj.attempt_id)
            if attempt.answers.filter(marks_awarded__isnull=True).exists():
                return
            if attempt.awaiting_review:
                # Marking happens later, so it shouldn't move the student's streak.
                finalize_attempt(attempt, update_streak=False)
            else:
                # A correction after finalising fixes the score; XP and mastery stay as first recorded.
                attempt.score = sum(attempt.answers.values_list("marks_awarded", flat=True))
                attempt.save(update_fields=["score"])


class StudyPlanItemInline(admin.TabularInline):
    model = StudyPlanItem
    extra = 0
    fields = ("scheduled_date", "order", "item_type", "lesson", "topic", "completed", "completed_at")
    raw_id_fields = ("lesson", "topic")


@admin.register(StudyPlan)
class StudyPlanAdmin(admin.ModelAdmin):
    list_display = ("user", "subject", "target_date", "is_active", "created_at")
    list_filter = ("is_active", "subject")
    search_fields = ("user__username",)
    raw_id_fields = ("user",)
    inlines = (StudyPlanItemInline,)


@admin.register(FlashcardState)
class FlashcardStateAdmin(admin.ModelAdmin):
    list_display = ("user", "question", "due_at", "interval_days", "reps", "ease", "last_reviewed_at")
    list_filter = ("question__subject",)
    list_select_related = ("user", "question")
    search_fields = ("user__username", "question__text")
    raw_id_fields = ("user", "question")


@admin.register(TopicMasteryStat)
class TopicMasteryStatAdmin(admin.ModelAdmin):
    """Read-only: totals are frozen at answer time and only record_attempt should write them."""
    list_display = ("user", "topic", "difficulty", "n", "weighted_correct", "weighted_total", "updated_at")
    list_filter = ("topic__subject", "difficulty")
    list_select_related = ("user", "topic")
    search_fields = ("user__username", "topic__name")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
