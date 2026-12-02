"""Tell me where my report disagrees with the reference.

    python check_report.py

It compares your build_report() with data/reference_report.csv column by column
and prints the first few rows that differ. It does not mark anything; it is here
so that "mine looks about right" is never the test.
"""

import numpy as np
import pandas as pd

from dugout.loader import load_players, load_teams
from dugout.matches import load_match
from dugout.report import build_report, class_leaderboard
from dugout.season import load_deliveries
from dugout.tally import player_roles

NUMERIC = [
    "matches", "runs", "balls_faced", "strike_rate", "fours", "sixes", "wickets",
    "overs_bowled", "runs_conceded", "economy", "maidens", "catches", "stumpings",
    "run_outs", "batting_points", "bowling_points", "fielding_points",
    "total_points", "credits", "points_per_credit",
]


def compare_reports():
    players = load_players("data/players.csv")

    try:
        mine = build_report(load_deliveries(), players)
    except Exception as error:
        print(f"  build_report() raised {type(error).__name__}: {error}")
        return
    if mine is None:
        print("  build_report() is not written yet.")
        return

    want = pd.read_csv("data/reference_report.csv")

    missing = [c for c in want.columns if c not in mine.columns]
    extra = [c for c in mine.columns if c not in want.columns]
    if missing:
        print(f"  columns missing from your report: {missing}")
    if extra:
        print(f"  columns in your report that the reference has not: {extra}")
    if missing:
        return

    if len(mine) != len(want):
        print(f"  row count: you have {len(mine)}, the reference has {len(want)}")
        only_mine = sorted(set(mine['player']) - set(want['player']))[:5]
        only_want = sorted(set(want['player']) - set(mine['player']))[:5]
        if only_mine:
            print(f"    players only in yours:  {only_mine}")
        if only_want:
            print(f"    players only in theirs: {only_want}")

    a = mine.set_index("player").sort_index()
    b = want.set_index("player").sort_index()
    shared = a.index.intersection(b.index)
    a, b = a.loc[shared], b.loc[shared]

    print(f"  comparing {len(shared)} players")
    clean = True

    for column in NUMERIC:
        left = pd.to_numeric(a[column], errors="coerce")
        right = pd.to_numeric(b[column], errors="coerce")
        # Both empty counts as agreement: a man who never bowled has no economy
        both_blank = left.isna() & right.isna()
        off = (~both_blank) & (~np.isclose(left.fillna(-999), right.fillna(-999), atol=0.051))

        if off.any():
            clean = False
            names = list(a.index[off])[:3]
            print(f"  [WRONG] {column}: {int(off.sum())} players differ. First:")
            for name in names:
                print(f"            {name}: you {left[name]!r}, reference {right[name]!r}")
        else:
            print(f"  [  ok  ] {column}")

    if clean:
        print("  Every column matches the reference to 1 decimal place.")


def compare_leaderboard():
    players = load_players("data/players.csv")
    roles = player_roles(players)
    teams = load_teams("data/class_teams.csv", players)
    season = [load_match(f"data/matches/match_{n:02d}.json") for n in range(1, 13)]

    try:
        mine = class_leaderboard(teams, season, roles)
    except Exception as error:
        print(f"  class_leaderboard() raised {type(error).__name__}: {error}")
        return
    if mine is None:
        print("  class_leaderboard() is not written yet.")
        return

    want = pd.read_csv("data/leaderboard_after_match12.csv")
    a = dict(zip(mine["owner"], mine["total_points"]))
    clean = True

    for _, row in want.iterrows():
        got = a.get(row["owner"])
        if got is None:
            print(f"  [WRONG] {row['owner']} is not in your table")
            clean = False
        elif abs(float(got) - float(row["total_points"])) > 0.051:
            print(f"  [WRONG] {row['owner']}: you {got}, official {row['total_points']}")
            clean = False
        else:
            print(f"  [  ok  ] {row['owner']}  {row['total_points']}")

    if clean:
        print("  Your leaderboard is the official leaderboard.")


print()
print("  Season report  (Session 12)")
print("  " + "-" * 68)
compare_reports()
print()
print("  Class leaderboard  (Session 12)")
print("  " + "-" * 68)
compare_leaderboard()
print()
