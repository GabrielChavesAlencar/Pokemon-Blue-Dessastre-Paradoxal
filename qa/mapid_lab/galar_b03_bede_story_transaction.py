"""Galar B03: synthetic contact/receipt transaction, never an engine event."""
from dataclasses import dataclass

from galar_b03_bede_field_placement import APPROACH, AT, EVENT_ID, FIELD, LABEL, MAP_ID
from galar_b03_bede_mine_roster import TEAM, TYPE
from galar_b03_story_requirements import CLOSED_SCOPE, NAMES, PLAN, assess, template, STAGES

MARKER = "MAPID_GALAR_B03_BEDE_STORY_TRANSACTION_SOURCE_OK"
PRIOR = NAMES[:2]
PHASES = ("begun", "graphical", "callback", "returned")


@dataclass(frozen=True)
class Contact:
    owner: object
    actor: object
    event: tuple
    pose: tuple
    input_kind: str
    region: str = "galar"
    mode: str = "owned_new_story"


@dataclass(frozen=True)
class Observation:
    owner: object
    actor: object
    battle: object
    phase: str
    decision: int
    scope: object = None  # only the model that started this fixture may accept it


class Model:
    """Consume one attempted contact at a time, with no storage or live game API."""

    def __init__(self, *, case, owner, actor, mode, region, prerequisites):
        if type(case) is not str or not case.startswith("disposable-fixture-"):
            raise ValueError("this model accepts only synthetic fixtures")
        self.case, self.owner, self.actor = case, owner, actor
        self.owned = (mode, region) == ("owned_new_story", "galar") and owner is not None and actor is not None
        witness = assess(prerequisites, case=case)
        self.prepared = (
            witness["fixture_observed"] == list(PRIOR)
            and witness["classification"] == ["would_accept_in_fixture"] * 2
        )
        self._scope = object()
        self._attempt = None
        self._used_battles = []
        self._would_win = False
        self._would_arrive = False
        seam = next(g for g in PLAN["interfaces"] if g["label"] == "mine_r04")
        self._seam = tuple((m["map"], tuple(m["stand"]), m["face"]) for m in seam["endpoints"])
        if PLAN["production_edges"] != 0 or self._seam != (
            (7026, (37, 1), "north"), (7014, (35, 34), "south")
        ):
            raise ValueError("the authored sealed seam differs")

    @property
    def witness_scope(self):
        return self._scope

    def _exact_contact(self, contact):
        return (
            type(contact) is Contact
            and contact.owner is self.owner and contact.actor is self.actor
            and contact.event == (MAP_ID, EVENT_ID, LABEL, AT, FIELD)
            and contact.pose == (MAP_ID, APPROACH, "north")
            and (contact.input_kind, contact.region, contact.mode) == ("action", "galar", "owned_new_story")
        )

    def begin(self, contact, *, accepted, trainer, roster, battle):
        if (not self.owned or not self.prepared or self._would_win or self._attempt is not None
                or not self._exact_contact(contact) or accepted is not True
                or trainer != (TYPE, LABEL) or roster != TEAM or battle is None
                or any(previous is battle for previous in self._used_battles)):
            return False
        self._attempt = battle
        self._used_battles.append(battle)
        return True

    def finish(self, contact, witness):
        battle, self._attempt = self._attempt, None  # consume even when refused
        if battle is None or not self._exact_contact(contact):
            return False
        observed = tuple(witness)
        if len(observed) != len(PHASES):
            return False
        for ob, phase, wanted in zip(observed, PHASES, (0, 1, 1, 1)):
            if not (
                type(ob) is Observation and ob.owner is self.owner
                and ob.actor is self.actor and ob.battle is battle and ob.scope is self._scope
                and ob.phase == phase and type(ob.decision) is int and ob.decision == wanted
            ):
                return False
        self._would_win = True
        return True

    def observe_crossing(self, *, owner, mode, region, label, departure, landing):
        if (owner is not self.owner or (mode, region) != ("owned_new_story", "galar")
                or label != "mine_r04" or not self._would_win):
            return False
        mine, route = self._seam
        if departure == mine and landing == route[:2]:
            self._would_arrive = True
            return True
        return bool(self._would_arrive and departure == route and landing == mine[:2])

    def report(self):
        return {
            "marker": MARKER,
            "source_only": True,
            "fixture_wins": int(self._would_win),
            "fixture_arrivals": int(self._would_arrive),
            "production_openings": dict.fromkeys(CLOSED_SCOPE, False),
            "live_receipts": 0,
            "events_installed": 0,
            "grants": 0,
            "saves_written": 0,
        }


if __name__ == "__main__":
    # Running the file is deliberately insufficient to create a modeled win.
    import json
    print(json.dumps(Model(case="disposable-fixture-bede", owner=object(), actor=object(),
                           mode="owned_new_story", region="galar",
                           prerequisites=[template(s, case="disposable-fixture-bede") for s in STAGES[:2]]).report()))
