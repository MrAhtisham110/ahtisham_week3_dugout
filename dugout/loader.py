"""Functions that read and write players and teams.

CSV is how the course data arrives. JSON is how teams are saved and how
they travel over the API, so both live here.
"""

import csv
import json

from dugout.models import Player, FantasyTeam, find_player


def load_players(path):
    """Return a dict of player id -> Player for every row in the CSV file at path."""

    players = {}

    with open(path, newline="", encoding="utf-8") as f:
        # DictReader turns each row into a dict keyed by the header names
        for row in csv.DictReader(f):
            player = Player.from_row(row)
            players[player.player_id] = player

    return players


def team_from_row(row, players):
    """Return a FantasyTeam built from one row (a dict) of a teams CSV file.

    The CSV stores player ids such as "P012;P089", so we use the players
    dict to turn each id back into a real Player object.
    """

    team = FantasyTeam(row["team_name"], row["owner"])

    for player_id in row["players"].split(";"):
        team.add_player(find_player(players, player_id.strip()))

    team.set_captain(
        find_player(players, row["captain"].strip()),
        find_player(players, row["vice_captain"].strip()),
    )

    return team


def load_team(path, players):
    """Return the first team in a teams CSV file, or None if the file has no teams."""

    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            return team_from_row(row, players)  # return on the first row only

    return None


def load_teams(path, players):
    """Return a list of every team in a teams CSV file."""

    teams = []

    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            teams.append(team_from_row(row, players))

    return teams


def read_team_rows(path):
    """Return the raw rows of a teams CSV file, without building any teams.

    Use this when a bad row must not stop the good ones: read the rows here,
    then build each team inside its own try block.
    """

    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_team_entries(path):
    """Return the raw entries of a teams JSON file, without building any teams."""

    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_teams_json(path, teams):
    """Write a list of FantasyTeams to a JSON file.

    indent=2 costs nothing and makes the file readable, which matters when
    you need to see why a team was rejected.
    """

    data = [team.to_dict() for team in teams]

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_teams_json(path, players):
    """Return a list of FantasyTeams read from a JSON file.

    Raises FileNotFoundError if the file is missing and
    json.JSONDecodeError if the file is not valid JSON.
    """

    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    return [FantasyTeam.from_dict(entry, players) for entry in data]
