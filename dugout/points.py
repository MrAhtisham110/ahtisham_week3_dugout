"""Fantasy scoring with NumPy.

DELIVERABLE 3. Every function in this file is yours to write. They arrive with
their name, their docstring and the word pass, and pass is the only line you
have to delete.

Work down the file in order. Each function is small, each one has an expected
answer you can check, and each one is used by the one below it. Run
    python check_points.py
after every two or three functions. It tells you which ones are right.

The scoring rules are the frozen course rules. They are on the Fantasy rules
sheet and repeated here so you never have to go and look:

    Batting   1 point per run
              +1 per four, +2 per six
              bonus +8 at 30 runs, +16 at 50, +32 at 100 (the highest one only)
              -2 for a duck, unless the player's role is BOWL
    Bowling   25 per wicket (run outs are not the bowler's wicket)
              +8 if the wicket was bowled or lbw
              +12 per maiden over
              haul bonus +4 at 3 wickets, +8 at 4, +16 at 5 (the highest only)
    Fielding  8 per catch, 12 per stumping, 6 per run out
    Captain   points x 2        Vice-captain   points x 1.5
    Excluded  super overs; wides and no-balls are not balls faced
"""

import numpy as np

# The bonus tables, biggest first, so the first one that fits is the highest.
RUNS_BONUS = [(100, 32), (50, 16), (30, 8)]
HAUL_BONUS = [(5, 16), (4, 8), (3, 4)]

CAPTAIN_MULTIPLIER = 2.0
VICE_CAPTAIN_MULTIPLIER = 1.5


# ---------------------------------------------------------------------------
# Session 9, part 1: four things an array can tell you
# ---------------------------------------------------------------------------

def total_runs(runs_off_bat):
    """Return the total runs scored off the bat.

    runs_off_bat is a NumPy array with one entry per ball, as in
    array([0, 4, 1, 6, 0, 1]).

    One array method does the whole job. No loop, no running total.

    Check: innings I1 in worked_innings.csv gives 106.
    """

    return int(np.asarray(runs_off_bat).sum())


def count_boundaries(runs_off_bat, value):
    """Return how many balls went for exactly `value` runs off the bat.

    Comparing an array with a number gives you an array of True and False.
    Adding up that array counts the Trues, because True counts as 1.

    Check: with value=4, innings I1 gives 7. With value=6 it gives 8.
    """

    return int((np.asarray(runs_off_bat) == value).sum())


def balls_faced(legal_ball):
    """Return the number of balls faced.

    legal_ball is an array of 1s and 0s, one per ball bowled to this batter.
    A wide or a no-ball is a 0, because the league rules do not count them.

    Check: innings I1 was 60 deliveries but only 56 balls faced.
    """

    return int(np.asarray(legal_ball).sum())


def strike_rate(runs_off_bat, legal_ball):
    """Return runs per 100 balls faced, rounded to 2 decimal places.

    Return 0.0 when no balls were faced, so that the function never divides
    by zero. A player who came in and was run out off a wide has faced none.

    Check: innings I1 gives 189.29.
    """

    balls = balls_faced(legal_ball)
    return round(total_runs(runs_off_bat) / balls * 100, 2) if balls else 0.0


# ---------------------------------------------------------------------------
# Session 9, part 2: the batting rules
# ---------------------------------------------------------------------------

def highest_bonus(value, table):
    """Return the largest bonus the value has earned, or 0 if it earned none.

    table is a list of (threshold, bonus) pairs, biggest threshold first, such
    as RUNS_BONUS. Walk it from the top and return the first bonus whose
    threshold the value has reached. Because the table is in that order, the
    first match is the highest, which is what the rules ask for.

    This is four lines and it stops three different bugs: a 50 must not also
    collect the +8 for 30, and a 106 must not collect all three.

    Check: highest_bonus(106, RUNS_BONUS) is 32. highest_bonus(29, RUNS_BONUS)
    is 0. highest_bonus(50, RUNS_BONUS) is 16, not 24.
    """

    for threshold, bonus in table:
        if value >= threshold:
            return bonus
    return 0


def is_duck(runs_off_bat, legal_ball, dismissed, role):
    """Return True if this innings is a duck that costs the player 2 points.

    All four of these have to be true at once:
        the player was dismissed
        they scored no runs off the bat
        they faced at least one ball
        their role is not BOWL

    A not-out 0 is not a duck. A bowler's duck is not punished, because the
    league does not expect a number eleven to bat.

    Check: innings I4 (RR Rossouw, BAT, out for 0 off 5) is True.
           Innings I5 (AS Joseph, BOWL, out for 0 off 1) is False.
    """

    return bool(dismissed and total_runs(runs_off_bat) == 0 and balls_faced(legal_ball) > 0 and role != "BOWL")


def batting_points(card, role):
    """Return the batting points in one tally card.

    card is one value from match_arrays() in dugout/tally.py. The fields you
    need are card["runs_off_bat"], card["legal_ball"] and card["dismissed"].
    role is "WK", "BAT", "AR" or "BOWL".

    Build the answer from the functions above, in this order:
        the runs themselves
        +1 for every four, +2 for every six
        the highest milestone bonus
        -2 if it was a duck

    Do not write any new arithmetic on arrays here. If you find yourself
    typing .sum() in this function, one of the functions above is not finished.

    Check: the five innings in worked_innings_key.csv give
           161, 79, 47, -2 and 0.
    """

    runs = total_runs(card["runs_off_bat"])
    points = runs + count_boundaries(card["runs_off_bat"], 4)
    points += 2 * count_boundaries(card["runs_off_bat"], 6)
    points += highest_bonus(runs, RUNS_BONUS)
    if is_duck(card["runs_off_bat"], card["legal_ball"], card["dismissed"], role):
        points -= 2
    return points


# ---------------------------------------------------------------------------
# Session 9, part 3: the bowling rules
# ---------------------------------------------------------------------------

def overs_bowled(bowl_legal):
    """Return the number of overs bowled, as a number such as 3.5.

    An over is six legal balls. Count the legal balls and divide.

    Check: spell S1 in worked_spells.csv gives 4.0.
    """

    return round(balls_faced(bowl_legal) / 6, 1)


def economy(conceded, bowl_legal):
    """Return runs conceded per over, rounded to 2 decimal places.

    Return 0.0 if the bowler bowled no legal balls at all.

    Check: spell S1 gives 4.5. Spell S4 gives 2.75.
    """

    balls = balls_faced(bowl_legal)
    return round(np.asarray(conceded).sum() / balls * 6, 2) if balls else 0.0


def maiden_overs(conceded, bowl_legal, bowl_over):
    """Return how many maiden overs this bowler bowled.

    A maiden over is one where the bowler conceded nothing and bowled at least
    six legal balls. All three arrays line up ball for ball, so bowl_over tells
    you which over each ball belonged to.

    The shape of the answer: go through the over numbers this bowler appears in,
    one at a time. For each one, make a True/False array of which balls belong
    to that over, use it to pick out that over's conceded runs and legal balls,
    and decide. np.unique(bowl_over) gives you the over numbers without repeats.

    This is the one function in Session 9 that still needs a loop, because the
    question is asked per over rather than per ball.

    Check: spells S1, S2 and S3 give 0. Spell S4 (A Zampa) gives 1.
    """

    maidens = 0
    for over in np.unique(bowl_over):
        mask = bowl_over == over
        if np.asarray(conceded)[mask].sum() == 0 and np.asarray(bowl_legal)[mask].sum() >= 6:
            maidens += 1
    return int(maidens)


def bowling_points(card):
    """Return the bowling points in one tally card.

    The fields you need are card["conceded"], card["bowl_legal"],
    card["bowl_over"], card["wickets_credited"] and card["bowled_or_lbw"].

    25 per wicket, +8 per wicket that was bowled or lbw, +12 per maiden,
    plus the highest haul bonus. Economy is not worth points by itself; it
    goes in the Session 12 report.

    Check: the four spells in worked_spells_key.csv give 108, 79, 87 and 70.
    """

    wickets = int(card["wickets_credited"])
    return (25 * wickets + 8 * int(card["bowled_or_lbw"])
            + 12 * maiden_overs(card["conceded"], card["bowl_legal"], card["bowl_over"])
            + highest_bonus(wickets, HAUL_BONUS))


def fielding_points(card):
    """Return the fielding points in one tally card.

    8 per catch, 12 per stumping, 6 per run out. Three counts, no arrays.

    Check: a card with 2 catches and 1 run out gives 22.
    """

    return 8 * int(card["catches"]) + 12 * int(card["stumpings"]) + 6 * int(card["run_outs"])


def innings_worm(runs_off_bat):
    """Return the running total of the innings, ball by ball, as an array.

    This is the line every TV broadcast draws. It is one NumPy function; the
    name of it is in the Session 9 slides.

    Check: innings I1 starts array([1, 2, 2, 6, 7, ...]) and its last entry
    is 106, the same as total_runs.
    """

    return np.cumsum(np.asarray(runs_off_bat))


# ---------------------------------------------------------------------------
# Session 10: the points engine
# ---------------------------------------------------------------------------

def card_points(card, role):
    """Return everything one player earned in one match, as a dict.

    Return exactly these five keys, so that the rest of the project and the
    answer key agree with you:

        {"batting": ..., "bowling": ..., "fielding": ..., "total": ...,
         "role": role}

    total is the other three added up. No captain multiplier here: a player is
    captain of a team, not of a match, and the same player can be captain for
    one student and not for another.
    """

    batting = batting_points(card, role)
    bowling = bowling_points(card)
    fielding = fielding_points(card)
    return {"batting": batting, "bowling": bowling, "fielding": fielding,
            "total": batting + bowling + fielding, "role": role}


def score_match(match, roles):
    """Return a dict of player name -> the dict that card_points returns.

    match is a loaded match file. roles is a dict of player name -> role, which
    dugout.tally.player_roles() builds for you from the player pool.

    Use match_arrays() to get the cards, then card_points() on each one. A
    player who is in the match file but not in players.csv has no role; treat
    them as "BAT".

    Check: in match_08, Shadab Khan gets batting 98, bowling 87, fielding 8,
    total 193. Run check_points.py, which compares every player in matches 5
    to 9 with expected_points.csv.
    """

    from dugout.tally import match_arrays
    cards = match_arrays(match)
    return {name: card_points(card, roles.get(name, "BAT")) for name, card in cards.items()}


def multiplier_for(player, team):
    """Return 2.0 if this player is the team's captain, 1.5 if vice, else 1.0.

    team is a FantasyTeam, so it has team.captain and team.vice_captain, which
    are Player objects or None.
    """

    if team.captain is not None and player.player_id == team.captain.player_id:
        return CAPTAIN_MULTIPLIER
    if team.vice_captain is not None and player.player_id == team.vice_captain.player_id:
        return VICE_CAPTAIN_MULTIPLIER
    return 1.0


def team_match_points(team, match, roles):
    """Return what one fantasy team scored in one match.

    Return a dict shaped like this:

        {"total": 412.5,
         "players": [{"name": "Shadab Khan", "base": 193, "multiplier": 2.0,
                      "points": 386.0}, ...]}

    Only the eleven players in the team count. A player who did not play in
    this match scores 0, and must still appear in the list with 0, because a
    student looking at the output needs to see that their pick did nothing.

    Apply the multiplier once. Doubling the captain twice is the single
    commonest reason Deliverable 3 comes back Not yet.
    """

    scored = score_match(match, roles)
    rows = []
    total = 0.0
    for player in team.players:
        base = scored.get(player.name, {}).get("total", 0)
        multiplier = multiplier_for(player, team)
        points = base * multiplier
        total += points
        rows.append({"name": player.name, "base": base, "multiplier": multiplier, "points": points})
    return {"total": total, "players": rows}


def team_season_points(team, matches, roles):
    """Return what one fantasy team has scored across several matches.

    matches is a list of loaded match files, oldest first. Return:

        {"total": 1234.5,
         "per_match": [412.5, 198.0, ...]}

    per_match is in the same order as matches, so it can be printed as a form
    guide or drawn as a line.
    """

    per_match = [team_match_points(team, match, roles)["total"] for match in matches]
    return {"total": sum(per_match), "per_match": per_match}
