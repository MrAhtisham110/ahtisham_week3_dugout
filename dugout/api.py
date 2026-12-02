"""The Dugout web API.

Run it from the folder that holds main.py:

    uvicorn dugout.api:app --reload

then open http://127.0.0.1:8000/docs in a browser.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from dugout.errors import InvalidTeamError, PlayerNotFoundError
from dugout.loader import load_players, load_teams_json, save_teams_json
from dugout.matches import load_match
from dugout.models import FantasyTeam
from dugout.points import team_season_points, team_match_points
from dugout.tally import player_roles

PLAYERS_CSV = "data/players.csv"
TEAMS_JSON = "data/teams.json"

app = FastAPI(
    title="Dugout API",
    version="3.0",
    description="Browse the PSL player pool and register a fantasy team.",
)

# Loaded once, when the server starts, not on every request
players = load_players(PLAYERS_CSV)
roles = player_roles(players)

# The matches released so far, loaded once as well. Twelve match files on every
# request would make the endpoint take a second for no reason at all.
RELEASED = [f"data/matches/match_{number:02d}.json" for number in range(1, 13)]
season = [load_match(path) for path in RELEASED]

# Registered teams: team id -> FantasyTeam
teams = {}

try:
    for team in load_teams_json(TEAMS_JSON, players):
        teams[len(teams) + 1] = team
except FileNotFoundError:
    # No teams registered yet. The first POST /teams creates the file.
    pass


def next_team_id():
    """Team ids start at 1 and count up. Teams are never deleted, so this is enough."""

    return len(teams) + 1


def team_details(team_id, team):
    """Return one registered team as a dict of plain values."""

    used = team.total_credits()

    return {
        "team_id": team_id,
        "team_name": team.team_name,
        "owner": team.owner,
        "players": [player.to_dict() for player in team.players],
        "captain": team.captain.name,
        "vice_captain": team.vice_captain.name,
        "credits_used": used,
        "credits_left": round(100 - used, 1),  # floats need rounding or you get 2.5000000000000018
        "count_by_role": team.count_by_role(),
    }


class TeamIn(BaseModel):
    """The shape of the JSON body that POST /teams expects.

    FastAPI checks every request against this model before our code runs.
    A body with a missing field or a number where a string belongs is
    rejected with 422 and a message saying which field is wrong.
    """

    team_name: str = Field(min_length=1, max_length=40)
    owner: str = Field(min_length=1, max_length=40)
    player_ids: list[str]
    captain: str
    vice_captain: str


@app.get("/health")
def health():
    """Say that the server is up. The first thing to check when nothing works."""

    return {"status": "ok", "players": len(players), "teams": len(teams)}


@app.get("/players")
def list_players(role: str | None = None, franchise: str | None = None):
    """Return the player pool, filtered by role and franchise if asked.

    role and franchise arrive as query parameters, as in
    /players?role=BOWL&franchise=Karachi Kings
    """

    found = []

    for player in players.values():
        if role and player.role != role.upper():
            continue
        if franchise and player.franchise.lower() != franchise.lower():
            continue
        found.append(player.to_dict())

    return {"count": len(found), "players": found}


@app.get("/players/{player_id}")
def get_player(player_id: str):
    """Return one player by id, or 404 if there is no such player."""

    if player_id not in players:
        raise HTTPException(status_code=404, detail=f"No player with id {player_id}")

    return players[player_id].to_dict()


@app.post("/teams", status_code=201)
def register_team(team_in: TeamIn):
    """Register a fantasy team.

    201 and the new team id if the team is legal.
    404 if one of the player ids does not exist.
    400 if the team exists but breaks a league rule.
    """

    try:
        # model_dump() turns the Pydantic model back into a plain dict,
        # which is what FantasyTeam.from_dict expects
        team = FantasyTeam.from_dict(team_in.model_dump(), players)
    except PlayerNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))

    try:
        team.validate()
    except InvalidTeamError as error:
        raise HTTPException(
            status_code=400,
            detail={"message": str(error), "problems": error.problems},
        )

    team_id = next_team_id()
    teams[team_id] = team
    save_teams_json(TEAMS_JSON, list(teams.values()))

    return team_details(team_id, team)


@app.get("/teams/{team_id}")
def get_team(team_id: int):
    """Return one registered team by id, or 404 if it was never registered."""

    if team_id not in teams:
        raise HTTPException(status_code=404, detail=f"No team registered with id {team_id}")

    return team_details(team_id, teams[team_id])


@app.get("/teams")
def list_teams():
    """Return every registered team, newest last."""

    return {
        "count": len(teams),
        "teams": [
            {
                "team_id": team_id,
                "team_name": team.team_name,
                "owner": team.owner,
                "credits_used": team.total_credits(),
            }
            for team_id, team in sorted(teams.items())
        ],
    }


@app.get("/teams/{team_id}/points")
def get_team_points(team_id: int):
    """Return what a registered team has scored this season.

    DELIVERABLE 3. This is the one endpoint you add this week, and the only
    place where the points engine meets the API.

    404 if the team id was never registered. Check that first, exactly the way
    get_team() above does, and raise the same HTTPException.

    Otherwise call team_season_points(team, season, roles) and return:

        {"team_id": 1,
         "team_name": "Lahore Lions",
         "owner": "Ayesha",
         "matches_played": 12,
         "total_points": 1359.5,
         "per_match": [102.0, 88.5, ...],
         "players": [...]}

    players is the breakdown from the most recent match, so that whoever reads
    the reply can see which of their picks is carrying the team.

    Two things the marking looks for:
      - a team that has scored nothing returns 0, not an error
      - these numbers are the same numbers your class_leaderboard() prints.
        They come from the same function, so they will be, unless you are
        tempted to work them out again here. Do not be.
    """

    if team_id not in teams:
        raise HTTPException(status_code=404, detail=f"No team registered with id {team_id}")
    team = teams[team_id]
    scored = team_season_points(team, season, roles)
    latest = team_match_points(team, season[-1], roles) if season else {"players": []}
    return {
        "team_id": team_id,
        "team_name": team.team_name,
        "owner": team.owner,
        "matches_played": len(season),
        "total_points": scored["total"],
        "per_match": scored["per_match"],
        "players": latest["players"],
    }
