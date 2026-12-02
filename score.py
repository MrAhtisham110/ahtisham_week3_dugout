"""Score your own team with whatever you have written so far.

    python score.py

GIVEN TO YOU. Not part of the deliverable. It calls your functions and prints
what comes back, so that you can watch your own team's season appear as the
engine comes alive. Early on it will say that functions are missing. That is
the point: run it again after every two or three.
"""

from dugout.errors import PlayerNotFoundError
from dugout.loader import load_players, load_team, load_teams
from dugout.matches import load_match
from dugout.tally import player_roles
import dugout.points as points

RELEASED = range(1, 13)


def main():
    players = load_players("data/players.csv")
    roles = player_roles(players)
    try:
        my_team = load_team("data/my_team.csv", players)
    except PlayerNotFoundError as error:
        print()
        print(f"data/my_team.csv does not hold a real team yet: {error}")
        print("Put your own eleven player ids in that file, the way you did in Week 1,")
        print("and run this again. The class leaderboard below still works.")
        my_team = None

    print()
    season = [load_match(f"data/matches/match_{number:02d}.json") for number in RELEASED]

    if my_team is not None:
        print(f"{my_team.team_name}, owned by {my_team.owner}")
        print(f"Captain {my_team.captain.name}, vice-captain {my_team.vice_captain.name}")
        print()
        show_team(my_team, season, roles)

    show_class(players, season, roles)


def show_team(my_team, season, roles):
    """Print one team's season, match by match, then the last match in detail."""

    scored = points.team_season_points(my_team, season, roles)
    if scored is None:
        print("team_season_points() is not written yet, so there is nothing to show.")
        print("Run python check_points.py to see which functions are done.")
        return

    print("Match by match:")
    for number, got in zip(RELEASED, scored["per_match"]):
        bar = "#" * int(got / 10)
        print(f"  match {number:2d}  {got:8.1f}  {bar}")
    print(f"  {'total':>8}  {scored['total']:8.1f}")
    print()

    latest = points.team_match_points(my_team, season[-1], roles)
    if latest:
        print("Who did what in the last match:")
        ranked = sorted(latest["players"], key=lambda row: -row["points"])
        for row in ranked:
            flag = ""
            if row["multiplier"] == 2.0:
                flag = "  (C)"
            elif row["multiplier"] == 1.5:
                flag = "  (VC)"
            print(f"  {row['name']:<24} {row['base']:5}  x{row['multiplier']}  "
                  f"= {row['points']:7.1f}{flag}")
        print()


def show_class(players, season, roles):
    """Print the whole class, ranked."""

    teams = load_teams("data/class_teams.csv", players)
    rows = []
    for team in teams:
        got = points.team_season_points(team, season, roles)
        if got is None:
            return
        rows.append((got["total"], team.owner, team.team_name))

    print("The class, after the matches released so far:")
    for place, (total, owner, name) in enumerate(sorted(rows, reverse=True), 1):
        print(f"  {place}. {owner:<10} {name:<18} {total:8.1f}")
    print()


if __name__ == "__main__":
    main()
