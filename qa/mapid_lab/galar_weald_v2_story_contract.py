"""Detached, executable source contract for Galar's first Weald visit.

No RMXP/party/Pokédex/bag/save I/O and no production install. A future adapter
must turn genuine engine events into these typed observations; none is mounted.
"""
from dataclasses import dataclass, replace
from enum import Enum

POSTWICK, WEALD, HOME = 7000, 7022, 7021
POST_GATE, FOREST_GATE = (7000,1,30), (7022,48,66)
ENTER, EXIT = "GALAR_WEALD_A_FROM_POSTWICK", "GALAR_WEALD_A_FROM_WEALD"
RESCUE_EXIT = "GALAR_WEALD_LEON_RESCUE_RETURN"
HOP_MARK = "galar.story.first-hop-battle.v1"
RETURN_MARK = "galar.story.initial-weald-return.v1"
MOM_MARK = "galar.story.post-weald-mom-balls.v1"
BALLS = ("POKEBALL",5)
# These are approved V2 walk-mask survey anchors, not activated native event IDs.
# The future bound Mom contact is on independently approved HOME (not in Weald).
BEATS = (
    ("skwovet_first",(39,65),("SKWOVET",2)),
    ("stone_bridge",(22,32),None),
    ("rookidee",(27,31),("ROOKIDEE",2)),
    ("first_cry",(30,29),None),
    ("skwovet_second",(35,28),("SKWOVET",3)),
    ("second_cry",(36,27),None),
    ("fog",(37,27),None),
    ("rescue",(37,27),None),
)
FOG_I = 6
FOG_ANCHOR = (WEALD,*BEATS[FOG_I][1])

@dataclass(frozen=True)
class Slot:
    owner: int
    starter: int
    def __post_init__(self):
        if any(type(v) is not int or not 0<=v<=0xFFFFFFFF for v in (self.owner,self.starter)):
            raise ValueError("owner/starter must be actual unsigned personal IDs")

@dataclass(frozen=True)
class State:
    slot: Slot
    chase: bool = False
    in_forest: bool = False
    beats: int = 0
    returned: bool = False
    mom_claimed: bool = False
    def __post_init__(self):
        if type(self.beats) is not int or not 0<=self.beats<=len(BEATS):
            raise ValueError("invalid chapter checkpoint")
        if any(type(v) is not bool for v in (self.chase,self.in_forest,self.returned,self.mom_claimed)):
            raise ValueError("wrong checkpoint flag type")
        if ((self.in_forest or self.beats) and not self.chase or
            self.returned and (self.beats!=len(BEATS) or self.in_forest) or
            self.mom_claimed and not self.returned):
            raise ValueError("impossible chapter checkpoint")

@dataclass(frozen=True)
class Observation:
    # Created ONLY from a future trusted physical/gameplay observer, which must
    # match the current slot epoch and current native map, interpreter and event.
    slot: Slot
    contact: str
    at: tuple
    payload: tuple = ()

@dataclass(frozen=True)
class Transfer:
    slot: Slot
    event: str
    departure: tuple
    arrival: tuple

@dataclass(frozen=True)
class HopCompletion:
    slot: Slot
    decision: int
    starter_able: bool
    milestone: str = HOP_MARK

class Outcome(Enum):
    WIN="win"
    FLED="successful_flee"
    LOSS="blackout"
    INTERRUPTED="interrupted"
    CAPTURED="capture"

def begin_chase(s, h, o):
    if (not s.chase and h.slot==o.slot==s.slot and h.milestone==HOP_MARK and
        type(h.decision) is int and h.decision in (1,2,5) and h.starter_able is True and
        o.contact=="wooloo_chase" and o.at==POST_GATE and o.payload==("WOOLOO","HOP","entry_opened")):
        return replace(s,chase=True)
    return s

def traverse(s,t):
    if t.slot!=s.slot or not s.chase or s.returned:
        return s
    if not s.in_forest and (t.event,t.departure,t.arrival)==(ENTER,POST_GATE,FOREST_GATE):
        return replace(s,in_forest=True)
    if s.in_forest and (t.event,t.departure,t.arrival)==(EXIT,FOREST_GATE,POST_GATE):
        # Voluntary return is not story advancement, even after all local beats.
        return replace(s,in_forest=False)
    if s.in_forest and s.beats==len(BEATS) and (t.event,t.departure,t.arrival)==(RESCUE_EXIT,FOG_ANCHOR,POST_GATE):
        return replace(s,in_forest=False,returned=True)
    return s

def next_beat(s):
    return BEATS[s.beats] if s.in_forest and s.beats<len(BEATS) else None

def matches(s,o):
    nxt=next_beat(s)
    return bool(nxt and o.slot==s.slot and o.contact==nxt[0] and o.at==(WEALD,*nxt[1]))

def encounter(s,o):
    """An encounter start is an intent, not a completion and not random grass."""
    return BEATS[s.beats][2] if matches(s,o) and not o.payload else None

def finish_encounter(s,o):
    if not matches(s,o):
        return s
    species_level=BEATS[s.beats][2]
    if species_level is None or len(o.payload)!=3 or o.payload[:2]!=species_level:
        return s
    # Original permits ordinary fleeing; a successful run is not a capture,
    # and loss/interruption must leave the same beat retryable.
    if o.payload[2] not in (Outcome.WIN,Outcome.FLED):
        return s
    return replace(s,beats=s.beats+1)

def recover_after_blackout(s,o,t):
    # Detached recovery policy: an adapter must witness both the genuine loss
    # and stock recovery at the approved Postwick safe stand. No token may
    # manufacture either action or write a completion receipt.
    if (matches(s,o) and BEATS[s.beats][2] and o.payload==(*BEATS[s.beats][2],Outcome.LOSS)
        and t.slot==s.slot and t.event=="GALAR_WEALD_BLACKOUT_RECOVERY"
        and t.departure==o.at and t.arrival==POST_GATE):
        return replace(s,in_forest=False)
    return s

def cue(s,o):
    if (matches(s,o) and o.contact in ("stone_bridge","first_cry","second_cry") and not o.payload):
        return replace(s,beats=s.beats+1)
    return s

@dataclass(frozen=True)
class FogScene:
    # Scene-only state. Do not publish/save it mid-scene; on restart redo fog.
    slot: Slot
    turns: int = 0
    damage: int = 0
    captures: int = 0
    escaped: bool = False
    chosen_legendary: bool = False
    def __post_init__(self):
        if type(self.turns) is not int or not 0<=self.turns<=3:
            raise ValueError("invalid fog turn count")

def start_fog(s,o):
    if matches(s,o) and o.contact=="fog" and not o.payload:
        return FogScene(s.slot)
    return None

def fog_input(scene, action):
    """A modal story scene, not a combat/XP/party/catch or pair adapter."""
    if scene.turns==3:
        return scene,"scene_finished"
    if action=="run":
        return scene,"escape_denied_no_turn"
    if action!="fight":
        return scene,"action_denied_no_turn"
    after=replace(scene,turns=scene.turns+1)
    return after, ("faded_after_three_turns" if after.turns==3 else "attack_ineffective")

def finish_fog(s,o,scene):
    if (matches(s,o) and o.contact=="fog" and o.payload==("faded_after_three_turns",) and
        scene==FogScene(s.slot,turns=3)):
        return replace(s,beats=s.beats+1)
    return s

def rescue(s,o):
    if matches(s,o) and o.contact=="rescue" and o.payload==("LEON","WOOLOO","safe"):
        return replace(s,beats=s.beats+1)
    return s

def return_receipt(s,active_slot):
    if s.returned and s.slot==active_slot:
        return {"schema":1,"milestone":RETURN_MARK,"owner_id":s.slot.owner,"starter_personal_id":s.slot.starter}
    return None

@dataclass(frozen=True)
class Delivery:
    before: State
    after: State
    reward: tuple
    idempotency: tuple

def mom_claim(s,o):
    # A real adapter must authenticate the verified Mom Action on HOME; a bare
    # map position/interaction or assertion that funds exist is not sufficient.
    if (return_receipt(s,o.slot) is None or s.mom_claimed or o.contact!="mom_farewell" or
        len(o.at)!=3 or o.at[0]!=HOME or o.payload!=("MOM","binding_verified")):
        return None
    return Delivery(s,replace(s,mom_claimed=True),BALLS,(MOM_MARK,s.slot.owner,s.slot.starter))

def capture_setup(s,active_slot):
    # After authenticated and atomic Mom grant commit, not merely forest return.
    if return_receipt(s,active_slot) and s.mom_claimed:
        return {"schema":1,"milestone":MOM_MARK,"owner_id":s.slot.owner,"starter_personal_id":s.slot.starter}
    return None
