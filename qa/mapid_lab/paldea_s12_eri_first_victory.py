"""First Eri source comparison; deliberately does not close Starfall Street."""
from enum import Enum
import paldea_s11_caph_carmen_barrage as caph


class Decision(Enum):
    UNVERIFIED = "unverified"
    INTRO = "intro"
    INVENTORY_ONLY = "inventory_only"
    ROSTER = "roster"
    VICTORY = "victory"
    AWARDS = "awards"


INTRO = ("eri_appears_after_caph_barrage",)
BATTLE = (*INTRO, "toxicroak_opens", "three_middle_pokemon_seen", "caph_starmobile_closes")
WIN = (*BATTLE, "eri_defeated", "eri_training_flashback")
REWARD = (*WIN, "eri_gives_fighting_star_badge", "caph_clear_photo",
          "eri_gives_tm167_close_combat")
LEAD = ("TOXICROAK", 55, "ordinary")
LUCARIO = ("LUCARIO", 55, "ordinary")
PASSIMIAN = ("PASSIMIAN", 55, "ordinary")
ANNIHILAPE = ("ANNIHILAPE", 56, "ordinary")
STAR = ("REVAVROOM", 56, "CAPH_STARMOBILE_FIGHTING")
MIDDLE = {LUCARIO, PASSIMIAN, ANNIHILAPE}
OBSERVED = ((LEAD, LUCARIO, PASSIMIAN, ANNIHILAPE, STAR),
            (LEAD, ANNIHILAPE, LUCARIO, PASSIMIAN, STAR))
AWARDS = ("FIGHTING_STAR_BADGE", (167, "CLOSE_COMBAT"))


def compare(*, prior, trace, roster=(), awards=()):
    if caph.compare(**prior) is not caph.Decision.BARRAGE_CLEAR:
        return Decision.UNVERIFIED
    if trace == INTRO and roster == () and awards == ():
        return Decision.INTRO
    if roster not in OBSERVED:
        if (trace == BATTLE and awards == () and len(roster) == 5
                and roster[0] == LEAD and roster[-1] == STAR
                and all(x in MIDDLE for x in roster[1:-1]) and set(roster[1:-1]) == MIDDLE):
            return Decision.INVENTORY_ONLY
        return Decision.UNVERIFIED
    if trace == BATTLE and awards == ():
        return Decision.ROSTER
    if trace == WIN and awards == ():
        return Decision.VICTORY
    if trace == REWARD and awards == AWARDS:
        return Decision.AWARDS
    return Decision.UNVERIFIED
