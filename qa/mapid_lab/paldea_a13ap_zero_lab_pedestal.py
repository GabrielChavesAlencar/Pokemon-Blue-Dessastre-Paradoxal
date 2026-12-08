"""Compare Zero Lab pedestal observations in detached QA, never run a game event."""
from dataclasses import dataclass
from enum import Enum


class Edition(Enum):
    SCARLET = "scarlet"
    VIOLET = "violet"


class Site(Enum):
    STORY_PEDESTAL = "base_story_time_machine_pedestal"
    WORK_ROOM = "first_floor_work_room"
    UNDERDEPTHS = "indigo_disk_underdepths"


class Book(Enum):
    SCARLET = "scarlet_book"
    VIOLET = "violet_book"


class Opponent(Enum):
    SADA = "ai_sada"
    TURO = "ai_turo"
    PARADISE_PROTOCOL = "later_paradise_protocol"


class Beat(Enum):
    PEDESTAL = "interaction_with_pedestal"
    INSERTION = "version_book_confirmed_and_inserted"
    OVERRIDE = "defense_program_intervenes"
    FIRST_AI = "first_ai_professor_battle_handoff"


@dataclass(frozen=True)
class Note:
    beat: Beat
    reported: Book | Opponent | None = None
    affirmative: bool | None = None


@dataclass(frozen=True)
class Comparison:
    exact_prefix: int = 0
    exact_sequence_observed: bool = False


def expected(edition):
    if edition is Edition.SCARLET:
        book, opponent = Book.SCARLET, Opponent.SADA
    elif edition is Edition.VIOLET:
        book, opponent = Book.VIOLET, Opponent.TURO
    else:
        return ()
    return (
        Note(Beat.PEDESTAL),
        Note(Beat.INSERTION, book, True),
        Note(Beat.OVERRIDE),
        Note(Beat.FIRST_AI, opponent),
    )


def compare(edition, site, observations):
    """Compare translated observation markers; no claim of authenticated traversal."""
    target = expected(edition)
    if not target or site is not Site.STORY_PEDESTAL or type(observations) is not tuple:
        return Comparison()
    prefix = 0
    for note, wanted in zip(observations, target):
        # Identity rejects integer truthiness, cross-edition symbols and aliases.
        if type(note) is not Note or (note.beat is not wanted.beat or
                note.reported is not wanted.reported or note.affirmative is not wanted.affirmative):
            break
        prefix += 1
    return Comparison(prefix, prefix == len(observations) == len(target))
