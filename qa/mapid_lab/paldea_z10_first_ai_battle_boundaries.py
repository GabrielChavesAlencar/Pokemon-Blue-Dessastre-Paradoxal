"""Detached Z09 + A13ap/aq composition; credits only the first AI fight."""
from enum import Enum, auto
import paldea_a13ap_zero_lab_pedestal as pedestal
import paldea_a13aq_zero_lab_first_ai as roster
import paldea_z09_zero_lab_ai_preparation as prep


class Decision(Enum):
    UNVERIFIED = auto()
    BOOK_INSERTED = auto()
    FIRST_AI_STARTED = auto()
    FIRST_AI_VICTORY = auto()


VERSIONS = {"SCARLET": (pedestal.Edition.SCARLET, pedestal.Opponent.SADA),
            "VIOLET": (pedestal.Edition.VIOLET, pedestal.Opponent.TURO)}
START = ("first_ai_battle_started",)
WIN = (*START, "player_defeats_first_ai_professor")


def compare(*, prior, edition, site, opponent, notes, result=(), team=()):
    version = VERSIONS.get(edition)
    if version is None or prior.get("edition") != edition or opponent is not version[1]:
        return Decision.UNVERIFIED
    if prep.compare(**prior) is not prep.Decision.PREPARATION_ONLY:
        return Decision.UNVERIFIED
    evidence = pedestal.compare(version[0], site, notes)
    if type(notes) is tuple and len(notes) == evidence.exact_prefix == 2 and result == team == ():
        return Decision.BOOK_INSERTED
    if not evidence.exact_sequence_observed:
        return Decision.UNVERIFIED
    if result == START and team == ():
        return Decision.FIRST_AI_STARTED
    if result == WIN:
        audit = roster.compare(version[0], site, opponent, team)
        if audit.roster_matches and audit.endpoints_match and audit.observed_trace is not None:
            return Decision.FIRST_AI_VICTORY
    return Decision.UNVERIFIED
