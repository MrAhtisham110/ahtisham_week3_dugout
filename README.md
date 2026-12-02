# Dugout — Week 3 starter

Week 3 adds the scoreboard. NumPy scores every ball, pandas reports on a whole
season, and the class leaderboard stops being something I print for you and
becomes something your own code produces.

## What is already here

Weeks 1 and 2, unchanged: `models.py`, `loader.py`, `rules.py`, `errors.py`,
`matches.py`, `api.py`. If you have been committing, this is your own code and
you can use your own copy instead.

One new module is **given to you**:

- `dugout/tally.py` — walks a match file and returns, for every player, their
  runs ball by ball as a NumPy array plus their wicket and catch counts. It is
  the Session 6 nested loop and nothing more. Read it once; you do not write it
  and it is not marked.

## What you write

| File | Sessions | Functions |
|---|---|---|
| `dugout/points.py` | 9 and 10 | 18 |
| `dugout/season.py` | 11 | 9 |
| `dugout/report.py` | 12 | 6 |
| `dugout/api.py` | 10 | 1 (`GET /teams/{id}/points`) |

Every one arrives with its name, its docstring and the word `pass`. Deleting
`pass` and writing the body is the deliverable. Work down each file in order:
the functions near the top are two or three lines and the ones below them are
built out of the ones above.

## Telling whether you are right

```
python check_points.py     # Sessions 9 and 10, 42 checks
python check_report.py     # Sessions 11 and 12, column by column
python score.py            # your own team's season, as far as it works
python -m dugout.season    # the six season questions
python -m dugout.report    # the report and the leaderboard
```

`check_points.py` prints one line per function: `ok`, `WRONG` with the two
numbers, or `--` for one you have not started. Run it every two or three
functions rather than at the end of the night.

## Setup

```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS or Linux
pip install -r requirements.txt
```

Then check the data arrived:

```
python -c "import pandas; print(pandas.read_csv('data/deliveries.csv').shape)"
```

`(7672, 22)` means you are ready.

## The data

| File | What it is |
|---|---|
| `data/matches/match_01..12.json` | This season, the twelve matches released so far |
| `data/deliveries.csv` | **Last** season, every ball, 7,672 rows |
| `data/worked_innings.csv` | Five innings, ball by ball, for Session 9 |
| `data/worked_spells.csv` | Four bowling spells, ball by ball |
| `data/*_key.csv` | The answers to those, so you can check yourself |
| `data/expected_points.csv` | Every player's points in matches 5 to 9 |
| `data/reference_report.csv` | What your Session 12 report should look like |
| `data/leaderboard_after_match12.csv` | The official class standings |

Two seasons, on purpose. `deliveries.csv` is last season, finished, and it is
what you analyse: it tells you who is worth their credits. The match files are
this season, still being played, and they are what the league is scored on.

Match data from [Cricsheet](https://cricsheet.org), free to use. Credit it in
your README in Week 4.

## Due

Deliverable 3, Friday 4 December, 11:59 PM. Read
`Week3_05_Deliverable_3_Brief.docx` for what is checked.
