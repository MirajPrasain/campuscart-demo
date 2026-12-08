# CampusCart live demo

Python + SQLite. Nothing to install, works offline.

**Start:** double-click `Start Demo.command`, or run `python3 app.py` in this folder.
**Stop:** press Ctrl+C. **Start over:** click "Reset data".

## Demo run (about 4 minutes, one part each)

| Who | Tab | Do | Say |
|---|---|---|---|
| Speaker 1 | Intro, then Tables | What SQLite is; pick a table, show its SQL | Each fact is stored once and linked by keys. |
| Speaker 2 | Reports | Category value, Order balances, Customer activity | $142 completed value. 1003 still owes $36. Morgan appears with 0 orders. |
| Speaker 3 | Checkout | Place 2 mice, then "Try 999", then raise the price | Success commits, failure rolls back, old orders keep $24. |
| Speaker 4 | Checks, then Challenges & takeaways | Run all checks, open a challenge or two | 12 of 12 pass; then what was hard and what comes next. |

Click "Reset data" before you begin.

If asked: slide 3 puts a customer-facing website out of scope. This page is only a window into the database for the demo.

## Files
- `schema.sql` the seven tables and their rules
- `seed.sql` the sample data
- `app.py` the seven reports, checkout and checks
- `notes.py` the "why" answers shown on screen
- `index.html` the screen
