"""Witnessed AI farewell and time-machine stop, not a campaign-clear flag."""
from enum import Enum, auto

import paldea_a13at_zero_lab_guardian_farewell as ending
import paldea_z12_paradise_guardian_victory as duel


class Decision(Enum):
    UNVERIFIED = auto()
    GUARDIAN_VICTORY_ONLY = auto()
    AI_RESUMED = auto()
    REBOOT_LINK_EXPLAINED = auto()
    AI_FAREWELL = auto()
    AI_DEPARTURE = auto()
    MACHINE_SHUTDOWN_OBSERVED = auto()


# Evidence markers, not prompts or claims of runtime control.
REBOOT_LINK = ("professor_ai_is_part_of_the_reboot_system",)
MACHINE_STOP = ("zero_lab_time_machine_stops_after_ai_departure",)
CHECKPOINTS = {
    ending.Evidence.AI_RESUMED: Decision.REBOOT_LINK_EXPLAINED,
    ending.Evidence.FAREWELL: Decision.AI_FAREWELL,
    ending.Evidence.DEPARTURE: Decision.AI_DEPARTURE,
}


def compare(*, prior, edition, scene, dialogue=(), explanation=(), aftermath=()):
    if (edition not in duel.WITNESSED_SEGMENTS or prior.get("edition") != edition or
            scene != ending.SCENE or duel.compare(**prior) is not duel.Decision.GUARDIAN_VICTORY or
            any(type(part) is not tuple for part in (dialogue, explanation, aftermath))):
        return Decision.UNVERIFIED
    context = ending.compare(scene, edition.lower(), prior["result"] + dialogue)
    if context is ending.Evidence.GUARDIAN_WON and not explanation and not aftermath:
        return Decision.GUARDIAN_VICTORY_ONLY
    if context is ending.Evidence.AI_RESUMED and not explanation and not aftermath:
        return Decision.AI_RESUMED
    step = CHECKPOINTS.get(context)
    if step is None or explanation != REBOOT_LINK:
        return Decision.UNVERIFIED
    if not aftermath:
        return step
    if step is Decision.AI_DEPARTURE and aftermath == MACHINE_STOP:
        return Decision.MACHINE_SHUTDOWN_OBSERVED
    return Decision.UNVERIFIED
