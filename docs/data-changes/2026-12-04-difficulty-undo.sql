-- Undo for the 2026-12-04 difficulty relabel on the live database.
-- 74 questions were easy (true/false, short answer, matching) and 35 hard (non-worded); all became medium.
begin;
update questions_question set difficulty = 'easy', updated_at = now() where id in (136,137,138,139,140,151,153,155,157,167,180,182,184,186,195,212,213,222,223,224,225,226,230,231,232,233,234,237,238,239,240,241,242,246,247,248,249,250,254,255,256,257,258,262,263,264,265,266,987,991,996,1005,1008,1024,1025,1043,1046,1080,1086,1123,1127,1129,1136,1140,1152,1191,1198,1200,1206,1217,1236,1244,1250,1261);
update questions_question set difficulty = 'hard', updated_at = now() where id in (69,79,89,99,109,119,124,178,192,194,198,199,980,981,995,1000,1001,1009,1051,1053,1058,1062,1078,1079,1084,1097,1101,1103,1109,1113,1118,1124,1131,1143,1160);
update quizzes_quiz set difficulty = '' where id = 1;
update quizzes_quiz set is_active = true, updated_at = now() where id = 137;
commit;
