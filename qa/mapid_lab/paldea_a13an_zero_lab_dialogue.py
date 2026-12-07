"""Source observation ordering only; not dialogue execution or a game gate."""
from dataclasses import dataclass
from enum import Enum
import paldea_a13am_zero_lab_entry_evidence as entry

Edition = entry.Edition
Carrier = entry.exterior.Carrier


class Speaker(Enum):
    AI_SADA = "ai_sada"
    AI_TURO = "ai_turo"


class Segment(Enum):
    WORK_ROOM = "first_floor_work_room"
    PRE_BOARDING = "separate_pre_boarding_instruction"


class Beat(Enum):
    SLEEP = "leaves_sleep_mode"
    GREETS = "greets_player"
    RECALL = "orders_rival_back_to_its_ball"
    TERRITORIAL = "player_partner_fled_after_rival_won"
    AI_DISCLOSURE = "ai_copy_original_died_in_station_four_incident"
    PROTECTION = "original_protected_player_partner"
    FIRST_CONTACT = "already_ai_when_contacting_clavell"
    STOP_MACHINE = "asks_player_to_stop_time_machine"
    FOLLOW = "asks_player_to_follow_answers_during_descent"
    LIFT_INSTRUCTION = "names_lower_level_and_asks_player_to_step_inside"


@dataclass(frozen=True)
class LineNote:
    speaker: Speaker
    segment: Segment
    beat: Beat
    edition_species: Carrier | None = None


def expected(edition):
    speaker, species = {
        Edition.SCARLET: (Speaker.AI_SADA, Carrier.KORAIDON),
        Edition.VIOLET: (Speaker.AI_TURO, Carrier.MIRAIDON),
    }[edition]
    return tuple(
        LineNote(speaker, Segment.PRE_BOARDING if beat is Beat.LIFT_INSTRUCTION else Segment.WORK_ROOM,
                 beat, species if beat in (Beat.RECALL, Beat.TERRITORIAL, Beat.PROTECTION) else None)
        for beat in Beat
    )


@dataclass(frozen=True)
class Comparison:
    exact_prefix: int = 0
    work_room_sequence_observed: bool = False
    lift_instruction_observed: bool = False


def compare(edition=None, detection=None, transcript=()):
    """Require A13am's terminal note shape; never authenticate its recorder or duplicate entry."""
    if type(edition) is not Edition or type(transcript) is not tuple:
        return Comparison()
    if type(detection) is not entry.Note or detection != entry.checkpoints(edition)[-1]:
        return Comparison()
    reference = expected(edition)
    if len(transcript) > len(reference) or any(
        type(observation) is not LineNote or observation != line
        for observation, line in zip(transcript, reference)
    ):
        return Comparison()
    n = len(transcript)
    return Comparison(n, n >= len(reference)-1, n == len(reference))
