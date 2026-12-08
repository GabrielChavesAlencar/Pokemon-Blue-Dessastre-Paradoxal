"""QA-only AL01ao: Verdant Cavern progress, with no game hooks or item writes.

Roster comes from the audited USUM source contract (95b27c2e).
Battle attempts and the party's trial-entry permission are opaque QA inputs.
"""
from dataclasses import dataclass
import json
from pathlib import Path

CONTRACT = json.loads(Path(__file__).with_name(
    "alola_verdant_source_contract.json").read_text(encoding="utf-8"))
TRACE = tuple(CONTRACT["trace"])


@dataclass(frozen=True, eq=False)
class Attempt:
    event: str
    opponent: tuple
    ally: tuple | None


class VerdantTrial:
    def __init__(self, edition):
        if edition not in CONTRACT["variants"]:
            raise ValueError("expected an explicit USUM edition")
        self._roster = CONTRACT["variants"][edition]
        self._wins = ()
        self._active = None
        self._claimed = False

    @property
    def next_event(self):
        return TRACE[len(self._wins)] if len(self._wins) < len(TRACE) else None

    def begin(self, *, local_story, event):
        if (local_story is not True or self._active is not None
                or self.next_event is None or event != self.next_event):
            return None
        opponent = (CONTRACT["team_skull"] if event == "team_skull"
                    else self._roster[event])
        ally = tuple(self._roster["ally"]) if event == "totem" else None
        self._active = Attempt(event, tuple(opponent), ally)
        return self._active

    def resolve(self, attempt, *, result, opponent):
        if (self._active is None or attempt is not self._active
                or opponent != attempt.opponent or result not in ("win", "loss", "escape")):
            return False
        self._active = None
        if result == "win":
            self._wins += (attempt.event,)
        return True

    def claim(self, *, event, grant):
        """The supplied adapter confirms a successful add; no native bag here."""
        if event != "ilima_reward" or self._wins != TRACE or self._claimed:
            return False
        # Fence re-entry even while the adapter is executing.
        self._claimed = True
        try:
            confirmed = grant(CONTRACT["reward_after_win"], 1) is True
        except Exception:
            self._claimed = False
            raise
        if not confirmed:
            self._claimed = False
        return confirmed
