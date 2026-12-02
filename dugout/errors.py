"""The errors Dugout raises when something is wrong.

Each class below inherits from Exception, so `raise` and `except` treat
them exactly like the built-in errors. DugoutError exists so that one
`except DugoutError` can catch any error this project raises.
"""


class DugoutError(Exception):
    """Base class for every error raised by Dugout."""


class PlayerNotFoundError(DugoutError):
    """Raised when a player id is not in the player pool."""

    def __init__(self, player_id):
        # Build the message, then hand it to Exception so that str(error) works
        super().__init__(f"No player with id {player_id}")
        self.player_id = player_id


class InvalidTeamError(DugoutError):
    """Raised when a team breaks one or more league rules."""

    def __init__(self, team_name, problems):
        super().__init__(f"{team_name} is not a legal team: " + "; ".join(problems))
        self.team_name = team_name
        self.problems = problems  # the list from check_rules(), kept for the caller
