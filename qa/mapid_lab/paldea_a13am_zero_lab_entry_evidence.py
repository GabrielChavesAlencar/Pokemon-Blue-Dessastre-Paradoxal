"""A13am: compare source notes for the separate Zero Lab arrival. Not an entry gate."""
from dataclasses import dataclass
from enum import Enum

import paldea_a13al_zero_lab_exterior_conflict as exterior

Edition = exterior.Edition


class Landmark(Enum):
    OUTER_PORTAL = "zero_lab_outer_portal"
    INNER_PASSAGE = "zero_lab_inner_access_passage"
    FIRST_FLOOR_WORK_ROOM = "zero_lab_first_floor_work_room"


class Recorded(Enum):
    PLAYER_APPROACH = "player_approach_after_arven_handoff"
    PLAYER_ON_INTERIOR_SIDE = "player_observed_inside_not_inferred_from_victory"
    PLAYER_REACHES_WORK_ROOM = "player_reaches_first_floor_work_room"
    DETECTION_BY_SADA_FIGURE = "sada_figure_detects_player"
    DETECTION_BY_TURO_FIGURE = "turo_figure_detects_player"


@dataclass(frozen=True)
class Note:
    landmark: Landmark
    recorded: Recorded


DETECTION = {
    Edition.SCARLET: Recorded.DETECTION_BY_SADA_FIGURE,
    Edition.VIOLET: Recorded.DETECTION_BY_TURO_FIGURE,
}


def checkpoints(edition):
    return (
        Note(Landmark.OUTER_PORTAL, Recorded.PLAYER_APPROACH),
        Note(Landmark.INNER_PASSAGE, Recorded.PLAYER_ON_INTERIOR_SIDE),
        Note(Landmark.FIRST_FLOOR_WORK_ROOM, Recorded.PLAYER_REACHES_WORK_ROOM),
        Note(Landmark.FIRST_FLOOR_WORK_ROOM, DETECTION[edition]),
    )


def matching_checkpoints(opening=None, edition=None, departure=(), landing=(), stations=(),
                         gate_trace=(), conflict=(), notes=()):
    """Number of exact source-scope checkpoints in an ordered observation prefix; no runtime decisions."""
    if type(edition) is not Edition or type(notes) is not tuple or not notes:
        return 0
    want = checkpoints(edition)
    if len(notes) > len(want):
        return 0
    if any(type(note) is not Note or type(note.landmark) is not Landmark
           or type(note.recorded) is not Recorded or note != exp
           for note, exp in zip(notes, want)):
        return 0
    outside_evidence = exterior.compare(opening, edition, departure, landing, stations, gate_trace, conflict)
    return len(notes) if outside_evidence.arven_handoff_observed else 0
