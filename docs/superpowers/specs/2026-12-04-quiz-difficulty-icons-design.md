# Quiz card difficulty icons

## Intent
The quiz cards under each lesson all show the same `?`. The icon should show how hard each quiz is, so students can compare them at a glance.

## Design
- On the lesson page cards, a quiz with a difficulty shows three bars in the 40px tile: 1 filled for Easy, 2 for Medium, 3 for Hard. Unfilled bars are faded.
- Tile colours use existing variables: Easy `--color-reef` on `--color-reef-bg`, Medium the current apricot tile, Hard `--color-incorrect` on `--color-incorrect-bg`.
- A quiz with no difficulty keeps today's `?`.
- The tile stays `aria-hidden`; screen readers get the level as hidden text, since a hand-made quiz title may not name it.
- Bars are drawn with CSS. No images or icon library.

## Files
- `templates/subjects/lesson_detail.html`: icon markup.
- `static/css/learn.css`: bar and colour rules.
- Every template linking `learn.css`: bump `?v=1.6` to `1.7`.

## Approaches
- **A. Difficulty bars (chosen):** compares quizzes at a glance; changes nothing for quizzes without a difficulty.
- **B. Progress icon:** more motivating, but partly repeats the score text and needs the best score fetched.

## Not included
Score or completion state on the icon, other pages, and filling in missing difficulties.

## Check
View a lesson with Easy, Medium, Hard and no-difficulty quizzes, on desktop and below 560px.
