# CLAUDE.md

Guidance for working in this repo. Read this first, then change code.

@AGENTS.md

## What this is

**compile/** (older branding: "CXCStudy") is an exam-prep platform for Caribbean CSEC IT and CAPE Computer Science students. Students read lessons, take quizzes and mock exams, review flashcards, and track progress with XP, streaks, leaderboards and study plans.

Owner: Phil (IT/CS teacher, Jamaica). Repo: `github.com/philquake/cxc_platform`.

**Scope decisions (don't build against these):**
- **One admin.** Phil is and will stay the only admin and the only marker. Don't add teacher roles, staff permission checks on admin actions, per-teacher filtering or "other teacher" options.
- **Open to anyone, not schools.** Students sign up and study on their own. No classes, groups, join codes, class dashboards or assignments. A class feature was built and removed (migration `progress/0013_delete_classroom`).
- **Pathways are invisible.** Students never pick a pathway and the site never tells them which one they are on.

## Stack

- Django 6.1, Python, PostgreSQL on Supabase (`DATABASE_URL`; `sslmode` comes from `DB_SSLMODE`, default `require`, set `disable` for local Postgres without SSL). Port 6543 (transaction pooler) switches to `CONN_MAX_AGE=0` and no server-side cursors; otherwise `CONN_MAX_AGE=600`
- Templates in top-level `templates/`, static in `static/` (plain CSS, no build step)
- Bootstrap 5.3.3 base CSS via a CDN `<link>` in `base.html` (no Bootstrap JS, no Python package; most styling is custom in `static/css/`)
- Django admin is restyled with `static/admin/css/shadcn.css` and `templates/admin/` (custom index with a stats dashboard)
- django-ckeditor-5 for lesson content (config name `extends`)
- Cloudinary for media via `apps.core.storage.SeekSafeCloudinaryStorage`
- WhiteNoise (`CompressedManifestStaticFilesStorage`) for static files
- Deployed on Render (HTTPS proxy: `SECURE_PROXY_SSL_HEADER`, `CSRF_TRUSTED_ORIGINS`)
- Google AdSense script in `templates/_adsense.html`, included via `{% block adsense %}` only on content pages (home, course, lesson, binary converter). Keep it off navigation screens (courses list, tools index, search, which is also `noindex`), thin tool pages (SQL, spreadsheet practice), legal, quiz, progress, account and error pages (AdSense inventory policy). `ads.txt` served from repo root via `apps/core/urls.py`

## Environment variables

Required: `DJANGO_SECRET_KEY`, `DATABASE_URL`, `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`.
Login throttling: django-axes locks an IP + username pair for 15 min after 5 failed logins (`AXES_PROXY_COUNT`, default 1, is the number of proxies in front of the app) (`/accounts/login/` and `/admin/`); it adds `axes_*` tables, so run `migrate` on deploy. When `DEBUG` is false, session/CSRF cookies are secure and HSTS is on (Render terminates HTTPS and sets `X-Forwarded-Proto`).
Optional: `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `EMAIL_BACKEND` (defaults to console), `DEFAULT_FROM_EMAIL`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DB_SSLMODE`, `REMINDER_FROM_EMAIL` (study reminder sender, default `compile/ <tutorcole15@gmail.com>`), `OLLAMA_URL` and `OLLAMA_MODEL` (only for `mark_with_ollama`, which runs on Phil's PC; defaults `http://127.0.0.1:11434` and `qwen3:4b-instruct-2507-q4_K_M`), `SITE_URL` (absolute base for links in reminder emails; defaults to the first `CSRF_TRUSTED_ORIGINS` entry), `GOOGLE_SITE_VERIFICATION` (Search Console HTML-tag token; adds the meta tag to `base.html` via `apps.core.context_processors`), `GA4_MEASUREMENT_ID` and `CLARITY_PROJECT_ID` (Google Analytics 4 and Microsoft Clarity; blank leaves the script out; loaded from `base.html` for non-staff only and only after the visitor clicks "Allow analytics" on the cookie banner (choice kept in `localStorage` key `analytics-consent`, changed from the footer "Cookie choices" link; the banner does not cover AdSense), so the standalone auth pages and the admin are never tracked; disclosed in privacy policy section 5).
Loaded from `.env` at the repo root via django-environ. Never commit it.

## Common commands

```
python manage.py runserver
python manage.py makemigrations
python manage.py migrate
python manage.py test                 # all apps (uses in-memory SQLite, never Supabase)
python manage.py test apps.progress   # one app
python manage.py collectstatic --noinput
python manage.py send_study_reminders   # daily Render cron job, evening Jamaica time
mark_with_ollama.bat                    # Phil's PC only: marks waiting worded answers with local Ollama (--dry-run previews); reads the live DATABASE_URL from the first line of the git-ignored `.env.live`
```

## Layout

```
config/            settings, root urls, wsgi/asgi, `admin_site.py` (groups the admin menu)
apps/
  core/            home, search, terms/privacy, /tools/ (binary converter), ads.txt, Cloudinary storage (no models)
  accounts/        signup/login/logout, account edit, password reset/change, Profile model + admin inline, `auth_extras` templatetags
  subjects/        Subject, Topic (exam_weight), subject/lesson views
  lessons/         Lesson (CKEditor5 content), LessonImage, `optimize_images` template filter
  questions/       Question (5 formats), Answer
  quizzes/         Quiz (practice or mock), QuizQuestion, mock exam generator service
  progress/        XP, streaks, attempts, flashcards (SM-2), mistake bank, study plans, analytics, pathways, `admin_dashboard` templatetag (admin index to-dos, stats and content map)
templates/         base.html, 404/500 + per-app folders (accounts, admin, core, legal, progress, quizzes, subjects)
static/css|js|admin/css|admin/js
```

## Data model (key relationships)

- `Subject` 1─* `Topic` (unique `subject+slug`; `exam_weight` drives mocks and study plans)
- `Subject` 1─* `Lesson` (unique `subject+slug` and `subject+lesson_number`; slug auto-generated from title on save). Student-facing lesson order is always `section_number` (unit), then `lesson_number`: `Lesson.Meta`, lesson reader, quiz "next lesson", study plan and dashboard all use it.
- `Question` belongs to Subject, Topic **and** Lesson (all required). `clean()` enforces they agree.
  - Formats: `multiple_choice`, `true_false`, `short_answer`, `matching`, `worded`
  - Open-ended formats need `expected_answer`; short answers may list alternatives separated by `|` (punctuation and case are ignored). Worded answers are marked by a teacher (`expected_answer` is the reference answer).
  - `marks` (default 1), `mark_scheme`, `hint`, `estimated_time_minutes`, and pathway flags `for_guided`/`for_adaptive`/`for_practice` (default all on). True/false may have no `Answer` rows (uses `expected_answer`). Matching uses `Answer.text` + `Answer.match_text`.
- `Quiz` is either a **practice quiz** (requires topic + lesson) or a **mock exam** (`is_mock=True`, no topic/lesson, optional `time_limit_minutes`). Enforced in `clean()` and a DB check constraint.
- `QuizQuestion` through table. For practice quizzes the question must match the quiz topic and lesson; for mocks only the subject.
- `progress`: `UserProgress` (XP, streak, levels need 500 XP for level 2, then 100 XP more per level: 600, 700, ...), `LessonProgress`, `QuizAttempt`/`QuizAnswer`, `XPTransaction` (one per lesson completion or quiz attempt), `FlashcardState` (SM-2), `TopicMasteryStat`, `StudyPlan`/`StudyPlanItem`.
- One `StudyPlan` per user+subject: `generate_plan` deletes the old ones before creating the new one.

## Key behaviours

- **Signup and email verification** (`accounts/views.py`): signup creates an inactive user with `Profile.awaiting_verification=True` and emails a one-time link (`default_token_generator`, expires after `PASSWORD_RESET_TIMEOUT`, 3 days). If sending fails the signup rolls back. Signing up again with the same username or email deletes the unverified account first, so a mistyped email never blocks a student. The link activates, clears the flag and signs the student in. Only never-logged-in inactive users with the flag can verify or resend, so an admin deactivation can't be undone by the student. Login tells an unverified student (right password only) to verify, with a resend link (`verify-email-resend`, same response whether or not anything was sent). Signed-in users with no email see a prompt in `base.html` to add one. Changing (or adding) an email on the profile page only takes effect from a signed link sent to the new address (`confirm-email-change`, 3 days, void once the email changes another way). Signup is capped at 100 new accounts an hour sitewide (`SIGNUPS_PER_HOUR`) so a script can't burn the mail quota. Verification resends, change links and password-reset emails are limited to one per address per 5 minutes via the cache (`DatabaseCache`, table `django_cache`, created by accounts migration 0006, so every worker shares it).

- **XP**: lesson complete = 50 XP, quiz = `25 + percentage // 5`, awarded only on a first completion or a strictly higher percentage than the user's previous best for that quiz (`finalize_attempt` and `complete_lesson` lock the user's `UserProgress` row so concurrent requests can't double-award; attempts are always recorded; past XP is untouched). The streak (`_touch_streak`) counts a day on any XP award, any quiz submission (even with no XP) and any flashcard review, but not on teacher marking. **Streak freeze**: one missed day per 7 is forgiven for free (`UserProgress.freeze_used_on`, `freeze_ready`); `_touch_streak` and `live_streak` both apply it. **Badges** (`progress.views.earned_badges`) are derived from existing data (longest streak 7/30, a Mastered lesson, 100 flashcards reviewed), not stored. Templates show `UserProgress.live_streak`, which reads 0 once a whole day is missed (the stored `current_streak` only changes on activity). Staff, superusers and deactivated accounts are excluded from leaderboards, and so is anyone who ticks `Profile.hide_from_leaderboard` ("Hide me from leaderboards" in profile settings).
- **Quiz scoring** (`progress.views.submit_quiz`): `QuizAttempt.score` is marks awarded out of `total_marks` (`total_questions` is just the count). Objective formats score all-or-nothing; text is normalized for short answer, true/false-without-answers and matching. Non-blank worded answers get `marks_awarded=None` and the attempt is `awaiting_review`; teachers mark them in the QuizAnswer admin ("Awaiting marking" filter, editable in the list), and the last mark calls `finalize_attempt` (score, flashcards, `record_attempt`, XP, no streak change) via `views.settle_attempt`, shared by the admin and `mark_with_ollama`. That command (run locally against the live DB, never on Render) asks a local Ollama model to mark pending worded answers, clamps marks to the question's maximum, prefixes feedback with "Marked by AI." and applies the marks straight away; an unusable reply leaves the answer pending, and Phil can still overwrite any mark in the admin. Pending attempts are excluded from best-score, lesson mastery, readiness and the admin average, and unmarked answers from the mistake bank, profile accuracy and study-plan mistake reviews. A student can't resubmit a quiz while an earlier attempt of it still has unmarked answers. Question statistics (admin list, quality flag, dashboard) count marked answers only, and the student dashboard shows "Being marked" instead of a provisional score. Answers short of full marks create or reset a `FlashcardState` due today.
- **Flashcards**: `FlashcardState.review()` implements SM-2 with ratings `again/hard/good/easy`. Reviews are posted via fetch from `flashcards.html`, which alerts the student if a rating fails to save.
- **Mastery** (`progress/analytics.py`): recency-weighted accuracy, 14-day half-life, needs 5+ answers (`MIN_EVIDENCE`) before a topic counts. Totals live in `TopicMasteryStat` (user+topic+difficulty), updated by `record_attempt` at the end of `submit_quiz`, so reads never scan answer history. Anything that creates `QuizAnswer` rows directly (tests, imports) must call `record_attempt`. Totals are frozen at answer time: later topic/difficulty edits or deleted attempts don't change them. Readiness = 70% topic mastery + 30% latest mock when a mock exists.
- **Study plan** (`progress/study_plan.py`): remaining lessons sorted by `exam_weight * (1 - accuracy)`, max 3 lessons/day, flashcard review after each lesson, mistake review for topics with misses, a quiz every 4th lesson. Picking a new exam date deletes the user's old plans for that subject (items cascade).
- **Mock exams**: generated from the Subject admin action (`quizzes/services.py`). Questions sampled per topic by weight. Shortages are not padded from other topics. The start time lives in the session (`mock-start-<quiz id>`, set on the first quiz page view, reused on reload, reset after 24h, popped on submit), so reloading resumes the timer and the recorded time can't be reset.
- **Lesson quizzes**: the Lesson admin action calls `generate_lesson_quizzes` to make inactive Easy (MCQ), Medium (T/F, MCQ, short answer, matching) and Hard (worded) practice quizzes from one topic+lesson, optionally one pathway. Format rules apply only here, not in `Question.clean()`. Any shortage raises unless "allow fewer" is ticked.
  - **Easy**: multiple choice only.
  - **Medium**: a mix of multiple choice, true/false, short answer and matching.
  - **Hard**: worded answers, marked by a teacher against the question's reference answer, mark scheme and explanation.
  - Generated quizzes are **auto-draw** (`Quiz.auto_draw`, `draw_size`): no fixed question rows. Each page load draws a fresh set from the lesson's active questions of that difficulty (`draw_lesson_questions`): unseen questions first, then ones last answered wrongly, then the rest. Default sizes are 8 / 8 / 4 (`DEFAULT_COUNTS`); a bank under 3 questions is not offered. The page signs the drawn ids (`drawn` field) and `submit_quiz` scores exactly that set, rejecting a missing or tampered value.
  - **Mastery vs the bank** (`subjects/views.py::_lesson_mastery`): the best-score level is capped by coverage, the share of the lesson's active questions the student has a marked answer for: under 40% caps at Familiar, under 70% at Proficient, and Mastered also needs 100% on a non-Easy quiz. The course page shows "x of y questions seen".
- **Tools** (`/tools/`, `/tools/binary-converter/`): public, ad-eligible SEO pages. The converter is all client-side (`static/js/binary_tools.js`, BigInt, textContent only): bases with fractions and working, sign-magnitude/one's/two's complement, add/subtract with overflow, ASCII, BCD, CAPE mantissa/exponent and IEEE 754, plus a Practice tab (random marked problems; each generator reuses the calculator's own helpers so answer and working can't drift apart). The page has canonical, JSON-LD (WebApplication + FAQPage) and sitemap entries; keep the FAQ text and JSON-LD in step. Tabs deep-link by hash (`#signed`, `#float`...).
- **Practice tools** (`/tools/sql-practice/`, `/tools/spreadsheet-practice/`): public, client-side, in the sitemap. SQL runs sql.js (SQLite WASM, cdnjs) on a seeded school DB; challenges are marked by comparing rows with a solution query on a clean DB (`static/js/sql_practice.js`). The spreadsheet page has its own small formula evaluator (`static/js/spreadsheet_practice.js`) and checks each formula on the real and on shifted data so typed-in answers fail.
- **SEO tags**: `base.html` sets the canonical link (path only, no query string), meta description and Open Graph tags for every page. Home (WebSite + EducationalOrganization), subject pages (Course + breadcrumbs) and lessons (LearningResource + breadcrumbs, description from the lesson text via the `plain_text` filter) add JSON-LD in `{% block seo %}`; values go through `escapejs`.
- **Search**: Postgres full-text (`@@` match on the `english` vectors in `apps/core/search.py`, ranked with `SearchRank`; GIN indexes from lessons `0005` and questions `0006` cover the same expressions, so change both together) when available, `icontains` fallback otherwise (used in tests on SQLite). Results only include lessons/questions whose subject and lesson are active, so every result link opens.
- **Question CSV** (`questions/importers.py`): the "Export selected questions to CSV" admin action writes the same columns the importer reads (`COLUMNS`). A blank `id` adds a question; an exported `id` updates it (needs change permission), reusing answer rows by matching text, then position, so past attempts keep their selected option. `pathways` is required on every row: `guided|adaptive|practice`, or `none`. Imports are all-or-nothing.
- **Pathways** (`progress/analytics.py::pathway_for`, `pathway_quizzes`): students never pick one and are never shown it. Per topic, a student is `guided` until the topic has `MIN_EVIDENCE` answers or while recency-weighted mastery is under 50%, `adaptive` (labelled "Personalised") from 50%, `practice` from 80%, so it moves as grades rise or slip. Quiz listings, the lesson reader and study-plan quiz links drop quizzes tagged for another pathway; untagged quizzes and mocks always show, and a lesson with nothing for the student's pathway keeps all its quizzes. Direct quiz links still open.
- **Study reminders** (`progress/management/commands/send_study_reminders.py`): run once each evening by a Render cron job. Emails non-staff students with an email who studied in the past 7 days but not yet today. A student with an active study plan whose exam date (`target_date`) is 1 to 30 days away (`COUNTDOWN_DAYS`) is emailed daily, with the days left. Everyone else is emailed only 2, 4 or 7 days after their last study day (`NUDGE_DAYS`), and only when something is pending: flashcards due, today's study-plan items (quiz items are skipped because their completion isn't stored), or a live streak. Sent from `REMINDER_FROM_EMAIL`. Students opt out with `Profile.study_reminders` in profile settings or the signed one-click link in each email (`stop-reminders`, works signed out). One failed send is logged and skipped. A student is emailed at most once a day (shared-cache key), and the command also runs `clearsessions`.
- **Account data**: students download everything as JSON (`account-data`) and delete their own account with their password (`account-delete`, cascades all progress). Staff can't self-delete there.
- **Quiz page**: question order is shuffled on every render unless `Quiz.shuffle_questions` is off (prefetched as `quiz.question_list`). Hints show on non-mock quizzes.
- **Lesson images**: `optimize_images` filter injects Cloudinary transforms into `res.cloudinary.com/.../image/upload/` URLs in lesson HTML.

## URL conventions

- Subjects are addressed by `Subject.slug` (auto-generated from the name on first save, unique, editable in admin). `get_subject_or_404` also accepts the subject code. Templates build URLs with `subject.slug`.
- Namespaces: `subjects:`, `quizzes:`, `progress:`. Accounts and core URLs are un-namespaced (`login`, `signup`, `account`, `home`, `search`, `terms`, `privacy`).
- Redirects after auth/submit go through `apps.core.http.safe_next_url` (`url_has_allowed_host_and_scheme`). Use it for any new `next` handling.

## Conventions

- Keep structure lean: reuse existing models, views and CSS classes before adding new ones.
- Pedagogy first: every question should carry a real explanation.
- Light theme: navy (`--color-navy`, header/footer), apricot accent (`--color-accent`; use `--color-accent-ink` for apricot-toned text), sky, warm-white body (`--color-bg-body`, `--color-panel`). Use the CSS variables in `static/css/base.css`. Don't hard-code colors.
- Mobile breakpoints in use: 900px, 760px, 560px (a few pages also use 959px, 680px, 640px, 480px, 420px). New components need at least the 560px rule.
- Learning pages (landing page, courses, course page with expandable units and mastery meters, lesson reader with unit outline, stepped practice quiz) share `static/css/learn.css` and `static/js/quiz_stepper.js`. UI font is Figtree. The home page opens on a shelf of exercise books (`static/js/home.js`: `BOOKS` holds the sample questions, covers are one grey image, `static/img/book-cover.webp`, tinted by `background-blend-mode: hard-light` with `base.css` colours, plus inline SVG icons; mid-grey takes the colour, white and black stay); clicking one opens a `<dialog>` with that question. Lesson mastery (Attempted/Familiar/Proficient/Mastered) comes from the best quiz score per lesson (`subjects/views.py::_lesson_mastery`). Progress pages share a navy page band via `static/css/progress_learn.css` (loaded after `progress.css`).
- Page CSS lives in `static/css/<feature>.css` and is loaded through `{% block extra_css %}`. Bump the `?v=` query string when a cached stylesheet changes (currently `3.6` for `base.css`, `3.2` for `layout.css`, `2.7` for `site.css`).
- Views use function-based style. Many files indent with tabs (progress/views, quizzes/views, tests). Match the file you're editing; don't reformat whole files.
- Auth templates (`templates/accounts/*.html`) are standalone pages using `auth.css`, not `base.html`.
- 404 page (`templates/404.html`, `static/css/not_found.css`) has search plus subject/home links and no ads; it only renders with `DEBUG=False`. `500.html` is standalone with inline styles.
- Legal pages (`templates/legal/`): the privacy policy discloses Google AdSense cookies and opt-outs (section 5) and says the site is not directed at under-13s. Terms of Use are adapted from the General Legal (CC0) template: Jamaican law, liability capped at fees paid in the prior 12 months or US$50, no arbitration or US state clauses. Bump the "Last updated" date when either changes, and keep them consistent with what the site actually does (ads, cookies, data).
- Admin customisation matters: dashboard on the admin index (`templates/admin/index.html`, gated per view permission): a to-do row (awaiting marking, unresolved question reports, choice questions with no correct answer), quick actions, stats, attempts chart, flagged questions, a per-subject content map (each lesson's Easy/Medium/Hard bank, "off" under `MIN_DRAW`, "thin" under the level's draw size, average score, open issues; a fixed number of queries for the whole site) and recent attempts. Django's app index pages extend the same template and only list models (`app_label` branch). The menu is grouped Review/Content/Students/System by `config/admin_site.py` (unlisted models land in System, folded until clicked, filtered or active); phones get it as "All admin pages" on the dashboard because Django hides the sidebar there. A question is only flagged (below 20% or above 95% correct) from `MIN_FLAG_RESPONSES` (10) marked answers, in the dashboard, the question list column and its filter alike (`apps/questions/admin.py`). Also: question analytics and filters (subject-scoped topic/lesson, pathway, usage, content gaps, response quality), CSV import/export, the marking queue (QuizAnswer admin; no add page; each row is drawn as a card by the "Marking cards" CSS in `shadcn.css`, keyed on the `list_display` method names, and `?marking=pending` lists oldest first), the Lesson "Generate Easy/Medium/Hard quizzes" action, Lesson "Activate/Deactivate selected lessons" actions (need change permission), topic/lesson filtering by subject on the quiz and question forms (`static/admin/js/quiz_admin.js`, options tagged by `quizzes.admin.tag_subjects`), lesson image picker (`static/admin/js/lesson_media.js`).

## Deployment gotchas

- `collectstatic` must run on deploy. WhiteNoise's manifest storage raises on missing static references, so a template referencing a nonexistent file will 500 in production.
- Cloudinary uploads need the file pointer rewound; that is why `SeekSafeCloudinaryStorage` exists. Keep it for both `DEFAULT` storage and `CKEDITOR_5_FILE_STORAGE`.
- `MEDIA_URL` is `media/` and is only served locally when `DEBUG=True`.
- Behind Render's proxy, `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` must include the production domain.
- Migrations `questions/0002`, `quizzes/0002` and `progress/0006` contain data migrations. Don't squash or reorder them casually.

## Known issues and cleanup candidates

- `apps.core` is not in `INSTALLED_APPS`. It works because it has no models, but add it if you introduce any.
- `StudyPlanItem` ordering and constraints changed in migration 0006. `TopicMasteryStat` is read-only in the admin (only `record_attempt` writes it).
- `complete_lesson` falls back to an inactive "General" topic (created on demand) when a subject has no active topics, only so the XP row has a topic.
- Templates now use "compile/" consistently; the repo name and README title still say "CXC Platform".
- `dashboard` runs a fixed handful of queries per subject (not per lesson or question). The study plan view loads the user's flashcard due dates once (`flashcard_due_dates`) and counts per item in Python.
- `AGENTS.md` holds separate agent-behaviour guidance ("lazy senior dev" style); keep it consistent with this file.
- `ads.txt` is read from the repo root; the test expects `google.com` in it.

## Testing notes

- Tests use `TestCase` and create their own Subject/Topic/Lesson/Question fixtures inline. There are no shared fixtures.
- Search tests patch `apps.core.views.connection` to simulate SQLite when needed.
- `QuizAnswer` rows created directly in tests need `marks_awarded` (e.g. `int(is_correct)`); without it they count as unmarked and are skipped by the mistake bank, accuracy and question statistics.
- When adding a feature, add a test in the owning app's `tests.py`. Cross-app flows (quiz submit, XP, flashcards) are tested in `apps/progress/tests.py`.
