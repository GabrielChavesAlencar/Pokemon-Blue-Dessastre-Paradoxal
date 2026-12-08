"""Battle/camp evidence for Quaking Earth; no runtime chart, routes, or state."""
from dataclasses import dataclass
from enum import Enum


class Decision(Enum):
    UNVERIFIED = "unverified"
    SOLO_BATTLE_ONLY = "solo_battle_only"
    PARTNER_BATTLE_ONLY = "partner_battle_only"
    SECOND_WIN_ONLY = "second_win_only"
    SOUR_CAMP_ONLY = "sour_camp_only"
    GLIDE_NOTICE = "glide_notice"


@dataclass(frozen=True)
class Beat:
    what: str
    subject: str


EDITION = {"SCARLET": ("GREAT_TUSK", "KORAIDON"),
           "VIOLET": ("IRON_TREADS", "MIRAIDON")}


def expectations(edition):
    titan, rider = EDITION[edition]
    solo = (Beat("asado_first_solo_battle", titan),)
    paired = (*solo, Beat("arven_joins_separate_battle", "SCOVILLAIN"),
              Beat("asado_second_partner_battle", titan))
    won = (*paired, Beat("second_battle_won", titan))
    camp = (*won, Beat("sour_herba_mystica_found", "ARVEN"),
            Beat("arven_sandwich_prepared", "SOUR_HERBA_MYSTICA"))
    return ((solo, Decision.SOLO_BATTLE_ONLY), (paired, Decision.PARTNER_BATTLE_ONLY),
            (won, Decision.SECOND_WIN_ONLY), (camp, Decision.SOUR_CAMP_ONLY),
            ((*camp, Beat("sandwich_shared", rider), Beat("glide_notice", rider)),
             Decision.GLIDE_NOTICE))


def compare(*, edition, trace):
    if edition not in EDITION:
        return Decision.UNVERIFIED
    return next((result for expected, result in expectations(edition) if trace == expected),
                Decision.UNVERIFIED)
