"""Compare source evidence from Z11 deployment up to guardian victory only."""
from enum import Enum, auto

import paldea_a13as_zero_lab_guardian_survival as survival
import paldea_a13at_zero_lab_guardian_farewell as ending
import paldea_z11_paradise_guardian_start as start


class Decision(Enum):
    UNVERIFIED = auto()
    DUEL_STARTED = auto()
    EARLY_SURVIVAL_OBSERVED = auto()
    WITNESSED_TERA_ATTACK = auto()
    GUARDIAN_VICTORY = auto()


# Named accounts, not the full set of legal combat paths. No HP or turn contract.
WITNESSED_SEGMENTS = {
    "SCARLET": ("endure_advice_not_followed", "partner_survives_giga_impact",
                "tera_orb_charged_after_rally", "partner_dragon_terastallizes",
                "partner_uses_tera_blast_on_guardian"),
    "VIOLET": ("player_chooses_endure", "tera_orb_lights", "partner_terastallizes",
               "partner_uses_tera_blast_on_guardian"),
}


def compare(*, prior, edition, early=(), finish=(), result=()):
    """Keep source traces separate, and recognize no story event after the battle."""
    if (edition not in WITNESSED_SEGMENTS or prior.get("edition") != edition or
            start.compare(**prior) is not start.Decision.GUARDIAN_CONFRONTATION_STARTED or
            any(type(part) is not tuple for part in (early, finish, result))):
        return Decision.UNVERIFIED
    if early:
        trace = survival.compare(start.first.VERSIONS[edition][0], prior["scene"],
                                 prior["notes"], early)
        if not trace.survival_sequence_observed:
            return Decision.UNVERIFIED
    if not finish:
        if result:
            return Decision.UNVERIFIED
        return Decision.EARLY_SURVIVAL_OBSERVED if early else Decision.DUEL_STARTED
    if finish != WITNESSED_SEGMENTS[edition]:
        return Decision.UNVERIFIED
    if not result:
        return Decision.WITNESSED_TERA_ATTACK
    if ending.compare(ending.SCENE, edition.lower(), result) is ending.Evidence.GUARDIAN_WON:
        return Decision.GUARDIAN_VICTORY
    return Decision.UNVERIFIED
