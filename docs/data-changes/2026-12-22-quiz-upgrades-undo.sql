-- Undoes the quiz upgrades made live on 2026-12-22 (after the lesson 2 changes).
-- Switches rows off instead of deleting them, so student attempts are kept.
begin;

-- Medium quizzes for CSEC lessons 3 to 8
update quizzes_quiz set is_active = false, updated_at = now()
where id between 200 and 205 and difficulty = 'medium';

-- The 14 Easy questions from 2026-12-22-easy-questions.sql
update questions_question set is_active = false, updated_at = now()
where id between 1679 and 1692 and difficulty = 'easy';

-- ATM matching question: earlier mark scheme
update questions_question set mark_scheme = '1 mark for each correct pair.', updated_at = now()
where id = 1669;

commit;
