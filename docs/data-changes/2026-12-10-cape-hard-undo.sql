-- Undo for the 2026-12-10 activation of the CAPE Unit 1 Hard quizzes on the live database.
-- 75 hard worded questions and 25 Hard quizzes were inactive and became active.
-- Module 1 (lessons 1-9) is question ids up to 310 and quizzes 11,13,16,18,21,22,25,35,36.
begin;
update questions_question set is_active = false, updated_at = now() where id in (143,144,158,159,173,174,187,188,202,203,217,218,272,273,274,287,288,289,290,291,292,293,294,295,308,309,310,323,324,325,338,339,340,353,354,355,368,369,370,383,384,385,398,399,400,413,414,415,428,429,430,443,444,445,458,459,460,473,474,475,488,489,490,503,504,505,518,519,520,533,534,535,548,549,550);
update quizzes_quiz set is_active = false, updated_at = now() where id in (11,13,16,18,21,22,25,35,36,39,44,45,47,52,54,55,60,63,64,68,70,74,78,81,83);
commit;
