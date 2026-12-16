-- Undo for the 2026-12-15 load of CSEC IT Hard questions on the live database.
-- Added 387 worded Hard questions (ids 1267-1653) and 42 Hard auto-draw quizzes (ids 156-197), all inactive.
-- To hide them again after switching them on, set is_active = false instead.
-- The deletes below are only for before any student has attempted them.
begin;
delete from quizzes_quiz where id between 156 and 197 and subject_id = 2 and difficulty = 'hard';
delete from questions_question where id between 1267 and 1653 and subject_id = 2 and difficulty = 'hard';
commit;
