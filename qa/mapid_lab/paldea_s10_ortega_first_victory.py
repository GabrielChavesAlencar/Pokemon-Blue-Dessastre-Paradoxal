"""Isolated evidence only: first Ortega and his immediate boss awards."""
from enum import Enum
import paldea_s09_ruchbah_harrington_barrage as ruchbah


class Decision(Enum):
    UNVERIFIED = "unverified"
    APPEARANCE = "appearance"
    INVENTORY_ONLY = "inventory_only"
    OBSERVED_ROSTER = "observed_roster"
    VICTORY = "victory"
    AWARDS = "awards"


INTRO = ("ortega_appears_after_ruchbah_barrage",)
BATTLE = (*INTRO, "azumarill_opens", "two_middle_pokemon_seen",
          "ruchbah_starmobile_closes")
WIN = (*BATTLE, "ortega_defeated", "ortega_flashback")
REWARD = (*WIN, "ortega_gives_fairy_star_badge", "ruchbah_clear_photo",
          "ortega_gives_tm079_dazzling_gleam")

LEAD = ("AZUMARILL", 50, "ordinary")
WIGGLYTUFF = ("WIGGLYTUFF", 50, "ordinary")
DACHSBUN = ("DACHSBUN", 51, "ordinary")
STAR = ("REVAVROOM", 50, "RUCHBAH_STARMOBILE_FAIRY")
WITNESSED_ORDER = (LEAD, WIGGLYTUFF, DACHSBUN, STAR)
UNATTESTED_ORDER_SAME_INVENTORY = (LEAD, DACHSBUN, WIGGLYTUFF, STAR)
AWARDS = ("FAIRY_STAR_BADGE", (79, "DAZZLING_GLEAM"))


def compare(*, prior, trace, roster=(), awards=()):
    if ruchbah.compare(**prior) is not ruchbah.Decision.BARRAGE_CLEAR:
        return Decision.UNVERIFIED
    if trace == INTRO and roster == () and awards == ():
        return Decision.APPEARANCE
    if roster == UNATTESTED_ORDER_SAME_INVENTORY and trace == BATTLE and awards == ():
        return Decision.INVENTORY_ONLY
    if roster != WITNESSED_ORDER:
        return Decision.UNVERIFIED
    if trace == BATTLE and awards == ():
        return Decision.OBSERVED_ROSTER
    if trace == WIN and awards == ():
        return Decision.VICTORY
    if trace == REWARD and awards == AWARDS:
        return Decision.AWARDS
    return Decision.UNVERIFIED
