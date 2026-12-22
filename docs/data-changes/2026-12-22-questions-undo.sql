-- Undoes the live question and quiz changes made on 2026-12-22.
-- Switches the new CSEC lesson 2 questions and quizzes off instead of deleting
-- them, because a delete would also remove students' attempts and answers.
begin;

-- Major Hardware Components: Easy and Medium
update quizzes_quiz set is_active = false, updated_at = now()
where id in (198, 199) and lesson_id = 6;

-- The 16 questions from 2026-12-22-csec-lesson-2-questions.csv
update questions_question set is_active = false, updated_at = now()
where id between 1654 and 1669 and lesson_id = 6;

-- CAPE Program Translation: the original wording
update questions_question
set text = 'The statement int counter = 4.60; passes syntax analysis but is wrong. Which compilation phase catches it?',
    explanation = 'Semantic analysis checks meaning, such as assigning a real value to an int.',
    updated_at = now()
where id = 1148;

commit;
