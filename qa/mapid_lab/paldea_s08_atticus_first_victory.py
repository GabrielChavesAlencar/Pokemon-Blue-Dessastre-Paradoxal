"""Compare witnessed first Atticus evidence; no runtime effects."""
from enum import Enum
import paldea_s07_navi_youssef_first_barrage as navi


class Decision(Enum):
    UNVERIFIED = "unverified"
    INTRO = "intro"
    ROSTER = "roster"
    VICTORY = "victory"
    AWARDS = "awards"


INTRO = ("atticus_appears_after_navi_barrage",)
BATTLE = (*INTRO, "skuntank_opens", "two_middle_pokemon_seen", "navi_starmobile_closes")
WIN = (*BATTLE, "atticus_defeated", "atticus_flashback")
REWARD = (*WIN, "atticus_gives_poison_star_badge", "navi_clear_photo",
          "atticus_gives_tm102_gunk_shot")
LEAD = ("SKUNTANK", 32, "ordinary")
MUK = ("MUK", 32, "ordinary")
CAR = ("REVAVROOM", 33, "ordinary")
STAR = ("REVAVROOM", 32, "NAVI_STARMOBILE_POISON")
OBSERVED = ((LEAD, CAR, MUK, STAR), (LEAD, MUK, CAR, STAR))
AWARDS = ("POISON_STAR_BADGE", (102, "GUNK_SHOT"))


def compare(*, prior, trace, roster=(), awards=()):
    if navi.compare(**prior) is not navi.Decision.BARRAGE_CLEAR:
        return Decision.UNVERIFIED
    if trace == INTRO and roster == () and awards == ():
        return Decision.INTRO
    if roster not in OBSERVED:
        return Decision.UNVERIFIED
    if trace == BATTLE and awards == ():
        return Decision.ROSTER
    if trace == WIN and awards == ():
        return Decision.VICTORY
    if trace == REWARD and awards == AWARDS:
        return Decision.AWARDS
    return Decision.UNVERIFIED
