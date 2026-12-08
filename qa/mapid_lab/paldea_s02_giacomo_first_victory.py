"""Compare first Segin boss evidence; no live battle, award or state changes."""
from enum import Enum

import paldea_s01_segin_first_barrage as barrage


class Decision(Enum):
    UNVERIFIED = "unverified"
    BOSS_INTRO_WITNESSED = "boss_intro_witnessed"
    BOSS_ROSTER_WITNESSED = "boss_roster_witnessed"
    BOSS_VICTORY_WITNESSED = "boss_victory_witnessed"
    BOSS_AWARDS_WITNESSED = "boss_awards_witnessed"


INTRO = ("giacomo_introduces_himself_after_barrage",)
BATTLE = (*INTRO, "giacomo_sends_pawniard", "giacomo_sends_segin_starmobile")
WIN = (*BATTLE, "player_defeats_giacomo", "giacomo_flashback")
AWARD = (*WIN, "giacomo_presents_dark_star_badge", "segin_clear_photo_shown",
         "giacomo_presents_tm062_foul_play")
ROSTER = (("PAWNIARD", 21, "ordinary"),
          ("REVAVROOM", 20, "SEGIN_STARMOBILE_DARK"))
AWARDS = ("DARK_STAR_BADGE", (62, "FOUL_PLAY"))


def compare(*, edition, squad, pre_trace, party_slots, announced_rules,
            barrage_result, trace, roster=(), awards=()):
    if (edition not in ("SCARLET", "VIOLET")
            or barrage.compare(squad=squad, trace=pre_trace, party_slots=party_slots,
                               announced_rules=announced_rules, result=barrage_result)
            is not barrage.Decision.BARRAGE_CLEAR_WITNESSED):
        return Decision.UNVERIFIED
    if trace == INTRO and roster == () and awards == ():
        return Decision.BOSS_INTRO_WITNESSED
    if roster != ROSTER:
        return Decision.UNVERIFIED
    if trace == BATTLE and awards == ():
        return Decision.BOSS_ROSTER_WITNESSED
    if trace == WIN and awards == ():
        return Decision.BOSS_VICTORY_WITNESSED
    # Both editions support the roster. This full badge/photo/TM trace was
    # specifically documented in Violet; absence of Scarlet proof is not denial.
    if edition == "VIOLET" and trace == AWARD and awards == AWARDS:
        return Decision.BOSS_AWARDS_WITNESSED
    return Decision.UNVERIFIED
