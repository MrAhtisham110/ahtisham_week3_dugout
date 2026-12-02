"""The season report, and the class leaderboard.

DELIVERABLE 3. Every function here is yours to write.

Two tables come out of this file, and they answer two different questions.

    build_report()      Last season, player by player: what they scored, how
                        fast, what they took, and how many fantasy points each
                        of their credits bought. This is the table you use to
                        decide who is worth picking.

    class_leaderboard() This season, team by team: where the seven teams in your
                        class actually stand after the matches released so far.

The first is history and it is finished. The second is the live league. Keep
them apart in your head and the file will stay simple.
"""

import pandas as pd
import numpy as np

from dugout.points import RUNS_BONUS, HAUL_BONUS
from dugout.tally import BOWLER_WICKETS, player_roles
from dugout.points import team_season_points


def per_match_tallies(deliveries):
    """Return one row per match per player, with everything needed to score them.

    This is the heart of the file and the reason it is written in pandas rather
    than with your Session 10 engine: the engine reads match files one at a
    time, and here you have the whole season already flattened into a table.

    Group by match_id and player and work out, for each one:

        runs, balls_faced, fours, sixes, dismissed       as a batter
        conceded, legal_balls, wickets, bowled_or_lbw, maidens    as a bowler
        catches, stumpings, run_outs                     in the field

    Return a DataFrame indexed by player with those columns, one row per match
    per player. Three groupbys, one per discipline, then join them.

    maidens needs one extra step, because a maiden is a fact about an over and
    not about a match: group by match, bowler and over first, decide which of
    those overs were maidens, then add them up per match per bowler. Two lines.

    Why per match and not per season: the milestone bonus is earned in a single
    innings and the haul bonus in a single match. Add a player's runs up over
    the whole season first and a man with thirteen scores of 40 collects a
    century bonus he never earned, and a bowler with 1 wicket in each of five
    matches collects a five-wicket haul. Both would be wrong by a lot.

    Expect missing values after the join: most batters never bowl. Fill them
    with 0 before you do any arithmetic.
    """

    df = deliveries.copy()
    df["is_four"] = df["runs_off_bat"] == 4
    df["is_six"] = df["runs_off_bat"] == 6
    df[["wicket_kind", "player_out", "fielder"]] = df[["wicket_kind", "player_out", "fielder"]].fillna("")
    keys = ["match_id"]

    batting = df.groupby(keys + ["batter"]).agg(
        runs=("runs_off_bat", "sum"), balls_faced=("legal_ball", "sum"),
        fours=("is_four", "sum"), sixes=("is_six", "sum"),
    ).rename_axis(index={"batter": "player"})
    dismissed = df.loc[df["player_out"] != "", keys + ["player_out"]].drop_duplicates()
    dismissed["dismissed"] = True
    batting = batting.reset_index().merge(dismissed.rename(columns={"player_out": "player"}), on=keys + ["player"], how="left")
    batting["dismissed"] = batting["dismissed"].fillna(False)
    batting = batting.set_index(keys + ["player"])

    bowling = df.groupby(keys + ["bowler"]).agg(
        runs_conceded=("bowler", "size"), legal_balls=("legal_ball", "sum")
    ).rename_axis(index={"bowler": "player"})
    bowling = bowling.reset_index()
    bowling["runs_conceded"] = df.assign(bowler_runs=df["runs_off_bat"] + df["wides"] + df["noballs"]).groupby(keys + ["bowler"])["bowler_runs"].sum().to_numpy()
    wicket_rows = df[df["wicket_kind"].isin(BOWLER_WICKETS)]
    wickets = wicket_rows.groupby(keys + ["bowler"]).size().rename("wickets").reset_index().rename(columns={"bowler": "player"})
    bowled = wicket_rows[wicket_rows["wicket_kind"].isin({"bowled", "lbw"})].groupby(keys + ["bowler"]).size().rename("bowled_or_lbw").reset_index().rename(columns={"bowler": "player"})
    bowling = bowling.merge(wickets, on=keys + ["player"], how="left").merge(bowled, on=keys + ["player"], how="left")
    bowling[["wickets", "bowled_or_lbw"]] = bowling[["wickets", "bowled_or_lbw"]].fillna(0)
    bowling["overs_bowled"] = bowling["legal_balls"] / 6
    bowling["maidens"] = 0
    for (match_id, player, over), group in df.groupby(keys + ["bowler", "over"]):
        if group["legal_ball"].sum() >= 6 and group["bowler"].iloc[0] == player and group["total_runs"].sub(group["byes"] + group["legbyes"]).sum() == 0:
            mask = (bowling["match_id"] == match_id) & (bowling["player"] == player)
            bowling.loc[mask, "maidens"] += 1
    bowling = bowling.set_index(keys + ["player"])

    field = []
    df["fielder_name"] = df["fielder"]
    df.loc[(df["wicket_kind"] == "caught and bowled") & (df["fielder_name"] == ""), "fielder_name"] = df["bowler"]
    for (match_id, fielder), group in df[df["fielder_name"] != ""].groupby(keys + ["fielder_name"]):
        field.append({"match_id": match_id, "player": fielder,
                      "catches": int((group["wicket_kind"].isin(["caught", "caught and bowled"])).sum()),
                      "stumpings": int((group["wicket_kind"] == "stumped").sum()),
                      "run_outs": int((group["wicket_kind"] == "run out").sum())})
    fielding = pd.DataFrame(field).set_index(keys + ["player"]) if field else pd.DataFrame()
    frames = [x for x in (batting, bowling, fielding) if not x.empty]
    result = pd.concat(frames, axis=1).fillna(0).reset_index()
    for col in ["runs", "balls_faced", "fours", "sixes", "legal_balls", "wickets", "bowled_or_lbw", "maidens", "catches", "stumpings", "run_outs"]:
        if col not in result: result[col] = 0
    return result


def add_match_points(tallies, roles):
    """Return the tallies with batting, bowling, fielding and total points added.

    The rules are the same rules as points.py, applied to a whole column at a
    time instead of to one card. np.select is the tool for the two bonus tables:
    it takes a list of conditions and a list of answers and picks the first
    condition that is true, which is exactly what "highest bonus only" means.

    Four columns out: batting_points, bowling_points, fielding_points and
    total_points. The rules are the same rules, in the same order, as points.py.

    One warning that costs people an hour: a milestone bonus and a haul bonus
    must come from the per-match rows, which is why this function takes the
    tallies and not the season totals. Check your work against your Session 10
    engine on a single match; the two must agree to the point, because they are
    the same rules written twice. If they disagree, the engine is right.
    """

    out = tallies.copy()
    roles = roles or {}
    out["batting_points"] = out["runs"] + out["fours"] + 2 * out["sixes"]
    out["batting_points"] += np.select([out["runs"] >= 100, out["runs"] >= 50, out["runs"] >= 30], [32, 16, 8], default=0)
    out["is_duck"] = (out["dismissed"] & (out["runs"] == 0) & (out["balls_faced"] > 0) & ~out["player"].map(roles).fillna("BAT").eq("BOWL"))
    out.loc[out["is_duck"], "batting_points"] -= 2
    out["bowling_points"] = 25 * out["wickets"] + 8 * out["bowled_or_lbw"] + 12 * out["maidens"]
    out["bowling_points"] += np.select([out["wickets"] >= 5, out["wickets"] >= 4, out["wickets"] >= 3], [16, 8, 4], default=0)
    out["fielding_points"] = 8 * out["catches"] + 12 * out["stumpings"] + 6 * out["run_outs"]
    out["total_points"] = out["batting_points"] + out["bowling_points"] + out["fielding_points"]
    return out.drop(columns=["is_duck"], errors="ignore")


def build_report(deliveries, players):
    """Return the season report: one row per player, sorted by total points.

    players is the pool loaded from players.csv, used for credits and roles.

    Columns, in this order:

        player, matches, runs, balls_faced, strike_rate, fours, sixes,
        wickets, overs_bowled, runs_conceded, economy,
        batting_points, bowling_points, fielding_points, total_points,
        credits, points_per_credit

    Round strike_rate, economy and points_per_credit to 2 decimals and
    overs_bowled to 1. Leave strike_rate and economy empty for a player who
    never batted or never bowled: 0.00 would read as a fact, and it is not one.

    About half the players in last season's data are not in players.csv, because
    they are no longer in the league. Their credits are missing and so is their
    points per credit. Do not drop them and do not fill the gap with a zero:
    they played, their runs are real, and a missing credit is the honest answer.
    Section 4.6 of the handout explains which merge keeps them.

    Check: your table should match data/reference_report.csv to 1 decimal.
    check_report.py tells you where it does not.
    """

    tallies = add_match_points(per_match_tallies(deliveries), player_roles(players))
    grouped = tallies.groupby("player")
    report = grouped.agg(matches=("match_id", "nunique"), runs=("runs", "sum"), balls_faced=("balls_faced", "sum"),
        fours=("fours", "sum"), sixes=("sixes", "sum"), wickets=("wickets", "sum"),
        overs_bowled=("overs_bowled", "sum"), runs_conceded=("runs_conceded", "sum"), maidens=("maidens", "sum"),
        catches=("catches", "sum"), stumpings=("stumpings", "sum"), run_outs=("run_outs", "sum"),
        batting_points=("batting_points", "sum"), bowling_points=("bowling_points", "sum"), fielding_points=("fielding_points", "sum"), total_points=("total_points", "sum")).reset_index()
    report["strike_rate"] = (report["runs"] / report["balls_faced"].replace(0, np.nan) * 100).round(2)
    report["economy"] = (report["runs_conceded"] / report["overs_bowled"].replace(0, np.nan)).round(2)
    pool = pd.DataFrame([p.to_dict() for p in players.values()]).rename(columns={"name": "player"})[["player", "credits"]]
    report = report.merge(pool, on="player", how="left")
    report["points_per_credit"] = (report["total_points"] / report["credits"]).round(2)
    report["overs_bowled"] = report["overs_bowled"].round(1)
    columns = ["player", "matches", "runs", "balls_faced", "strike_rate", "fours", "sixes", "wickets", "overs_bowled", "runs_conceded", "economy", "maidens", "catches", "stumpings", "run_outs", "batting_points", "bowling_points", "fielding_points", "total_points", "credits", "points_per_credit"]
    return report[columns].sort_values(["total_points", "player"], ascending=[False, True]).reset_index(drop=True)


def best_value(report, min_points=200):
    """Return the players who gave the most fantasy points per credit.

    Only players with at least min_points, because a 9.0-credit player who
    played one match and took a wicket is not a bargain, he is a small sample.
    Sort by points_per_credit, highest first.

    This is the table that decides your transfers, and in Week 4 it is the table
    the auto-pick twist is built on.
    """

    return report[report["total_points"] >= min_points].sort_values("points_per_credit", ascending=False)


def class_leaderboard(teams, matches, roles):
    """Return the class leaderboard as a DataFrame, highest total first.

    teams is the list of FantasyTeams from data/class_teams.csv. matches is a
    list of loaded match files from this season.

    Use team_season_points() from points.py. Do not rewrite the scoring here;
    if the number is wrong, it is wrong in one place.

    Columns: owner, team_name, total_points, and a rank starting at 1.

    Check: data/leaderboard_after_match12.csv is the official table after the
    twelve matches you have. If yours disagrees, the fault is almost always a
    captain multiplier, and almost always applied twice.
    """

    rows = []
    for team in teams:
        scored = team_season_points(team, matches, roles)
        rows.append({"owner": team.owner, "team_name": team.team_name, "total_points": scored["total"]})
    result = pd.DataFrame(rows).sort_values("total_points", ascending=False).reset_index(drop=True)
    result.insert(0, "rank", range(1, len(result) + 1))
    return result


def main():
    """Build both tables, print them, and save the report to report.csv.

    Save with index=False, or every row of your CSV starts with a number nobody
    asked for and the comparison with the reference fails on column one.
    """

    from dugout.loader import load_players, load_teams
    from dugout.matches import load_match
    from dugout.tally import player_roles
    from dugout.season import load_deliveries
    players = load_players("data/players.csv")
    deliveries = load_deliveries()
    report = build_report(deliveries, players)
    report.to_csv("report.csv", index=False)
    print(report.to_string(index=False))
    teams = load_teams("data/class_teams.csv", players)
    matches = [load_match(f"data/matches/match_{n:02d}.json") for n in range(1, 13)]
    print(class_leaderboard(teams, matches, player_roles(players)).to_string(index=False))


if __name__ == "__main__":
    main()
