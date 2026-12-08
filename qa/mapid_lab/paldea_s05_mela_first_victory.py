"""Source QA only: compare first Mela battle and immediate awards."""
from enum import Enum
import paldea_s04_schedar_first_barrage as schedar


class Decision(Enum):
    UNVERIFIED = "unverified"
    APPEARANCE = "appearance"
    ROSTER = "roster"
    VICTORY = "victory"
    AWARDS = "awards"


INTRO = ("mela_appears_after_schedar_barrage",)
BATTLE = (*INTRO, "torkoal_sent_out", "schedar_starmobile_sent_out")
WIN = (*BATTLE, "mela_defeated", "mela_flashback")
REWARD = (*WIN, "mela_gives_fire_star_badge", "schedar_clear_photo",
          "mela_gives_tm038_flame_charge")
ROSTER = (("TORKOAL", 27, "ordinary"), ("REVAVROOM", 26, "SCHEDAR_STARMOBILE_FIRE"))
AWARDS = ("FIRE_STAR_BADGE", (38, "FLAME_CHARGE"))


def compare(*, prior, trace, roster=(), awards=()):
    if schedar.compare(**prior) is not schedar.Decision.BARRAGE_CLEAR_WITNESSED:
        return Decision.UNVERIFIED
    if trace == INTRO and roster == () and awards == ():
        return Decision.APPEARANCE
    if roster != ROSTER:
        return Decision.UNVERIFIED
    if trace == BATTLE and awards == ():
        return Decision.ROSTER
    if trace == WIN and awards == ():
        return Decision.VICTORY
    if trace == REWARD and awards == AWARDS:
        return Decision.AWARDS
    return Decision.UNVERIFIED
