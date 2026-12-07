"""A11c: source-only Cascarrafa/Porto evidence sequencing, no auction mechanics."""
from dataclasses import dataclass
from enum import Enum


class Phase(Enum):
    NOT_STARTED = 0
    WALLET_ERRAND = 1
    HUGO_CLEARED = 2
    WALLET_ACKNOWLEDGED = 3
    TUTORIAL_ASSIGNED = 4
    TUTORIAL_WIN_VERIFIED = 5
    MARKET_TEST_PASSED = 6
    GYM_RECEPTION_REPORTED = 7


class Source(Enum):
    GYM_FIRST_APPROACH = "cascarrafa:staff_handoff_at_gym"
    HUGO_TEST = "porto_marinada:hugo_battle_outcome"
    MARKET_KOFU = "porto_marinada:kofu_tutorial_dialogue"
    MARKET_TUTORIAL = "porto_marinada:kofu_tutorial_auction"
    ORDINARY_MARKET = "porto_marinada:ordinary_market"
    GYM_RECEPTION = "cascarrafa:later_gym_reception"


class Event(Enum):
    WALLET_ERRAND_GIVEN = "wallet_errand_given"
    HUGO_RESULT = "hugo_result"
    WALLET_RETURN_ACKNOWLEDGED = "wallet_return_acknowledged"
    TUTORIAL_ASSIGNED = "tutorial_assigned"
    TUTORIAL_RESULT = "tutorial_result"
    KOFU_ACCEPTED_WAKAME = "kofu_accepted_wakame"
    REPORT_ACCEPTED = "report_accepted"


class Participant(Enum):
    PLAYER = "player"
    OPPONENT = "opponent"
    UNVERIFIED = "unverified"


class Subject(Enum):
    KOFU_WALLET = "kofu_wallet_dialogue_subject"
    HUGO_TRIAL = "hugo_trial_result"
    HOENN_WAKAME = "hoenn_wakame_tutorial_subject"
    OTHER_LOT = "ordinary_or_unrelated_lot"
    RETURN_TO_GYM = "cascarrafa_post_tutorial_report"


@dataclass(frozen=True)
class Receipt:
    source: Source
    event: Event
    subject: Subject
    winner: Participant | None = None


# Receipt labels model observations, not native actors, item IDs or custody.
_SEQUENCE = (
    Receipt(Source.GYM_FIRST_APPROACH,Event.WALLET_ERRAND_GIVEN,Subject.KOFU_WALLET),
    Receipt(Source.HUGO_TEST,Event.HUGO_RESULT,Subject.HUGO_TRIAL,Participant.PLAYER),
    Receipt(Source.MARKET_KOFU,Event.WALLET_RETURN_ACKNOWLEDGED,Subject.KOFU_WALLET),
    Receipt(Source.MARKET_KOFU,Event.TUTORIAL_ASSIGNED,Subject.HOENN_WAKAME),
    Receipt(Source.MARKET_TUTORIAL,Event.TUTORIAL_RESULT,Subject.HOENN_WAKAME,Participant.PLAYER),
    Receipt(Source.MARKET_KOFU,Event.KOFU_ACCEPTED_WAKAME,Subject.HOENN_WAKAME),
    Receipt(Source.GYM_RECEPTION,Event.REPORT_ACCEPTED,Subject.RETURN_TO_GYM),
)


def apply(phase: Phase, receipt: Receipt) -> Phase:
    """Require the next precisely scoped observation in the source trace."""
    if type(phase) is not Phase:
        raise TypeError("expected a Cascarrafa story phase")
    if type(receipt) is not Receipt or phase.value>=len(_SEQUENCE):
        return phase
    expected=_SEQUENCE[phase.value]
    if (receipt.source is expected.source and receipt.event is expected.event
            and receipt.subject is expected.subject and receipt.winner is expected.winner):
        return Phase(phase.value+1)
    return phase


def gym_handoff_ready(phase: Phase, at: Source) -> bool:
    """Observation only after the later reception report; never call or award a fight."""
    return phase is Phase.GYM_RECEPTION_REPORTED and at is Source.GYM_RECEPTION
