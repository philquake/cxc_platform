-- Renames the Functions lesson address. Run only after the /lessons/utc/ redirect is deployed.
update lessons_lesson set slug = 'functions-and-formulae', updated_at = now()
where slug = 'utc' and title = 'Functions and Formulae';

-- Undo:
-- update lessons_lesson set slug = 'utc', updated_at = now() where slug = 'functions-and-formulae';
