"""Detached model of Leon's initial offer; no runtime or persistent save changes."""
import json
from pathlib import Path
from dataclasses import dataclass, replace
import galar_b01d_terrain as terrain
import galar_postwick_pilot as postwick
import galar_wedgehurst as wedge
import galar_route01 as route

PLAN = Path(__file__).with_name("galar_b01e_postwick_cast_source.json")
CHOICES = frozenset(("GROOKEY","SCORBUNNY","SOBBLE"))
# Symbolic phase-owned IDs, never variables/events assigned in the game's registry.
OFFER_SLOT = "galar.b01e.postwick.initial_partner"
COURT = (7000,27,19)
EXPECTED_VISITS = (7000,7011,7001,7011,7000)
PHASE = "galar_b01e_first_leon_meeting"
MEETING = "galar:wedgehurst:first_leon_meeting"
FIXTURE_ENV = "b01e_source_only_no_native_producer"


@dataclass(frozen=True)
class ArrivalFixture:
    witness_scope: str
    profile: str
    phase: str
    visits: tuple
    meeting: str
    meeting_map: int
    local_return: tuple


@dataclass(frozen=True)
class InitialReceipt:
    profile: str
    slot: str
    species: str
    inserted_slot: int


@dataclass(frozen=True)
class ProfileFixture:
    # Only stable, opaque tokens from an in-memory test, not real Pokémon/save objects.
    profile: str
    party: tuple
    receipts: tuple
    campaign: str = "galar"


def check_candidate():
    doc = json.loads(PLAN.read_bytes())
    candidate = doc["outside_candidate"]
    post = terrain.read_doc("galar_postwick_layout.json")
    _,_,_,anchors,_ = postwick.terrain(post)
    registry = terrain.read_doc("extended_registry.json")
    candidates = terrain.read_doc("galar_lab_candidate.json")
    postwick.validate_id(registry,candidates)
    route.validate_ids(registry,candidates)
    wedge.validate_ids(registry,candidates)
    if (doc["active_events"] != 0 or doc["encounter_or_gift_active"] is not False or
        candidate["authorize_live_event"] is not False or
        candidate["after"] != "wedgehurst_leon_arrival_and_return_to_postwick" or
        (candidate["map_id"],*candidate["xy"]) != COURT or
        (post["map_id"],*anchors[candidate["anchor"]]) != COURT or
        doc["cast"]["leon"]["overworld"] != "NPC_SWSH_Leon" or
        set(doc["choices"]) != CHOICES):
        raise ValueError("live or unfounded offer")
    return COURT


def fixture_offer(state,arrival,where,choice,*,confirmed=False):
    """Pure reference oracle. No producer for genuine runtime receipts exists here."""
    reason = None
    if not isinstance(state,ProfileFixture) or type(state.party) is not tuple or type(state.receipts) is not tuple:
        return "invalid_profile_shape",state
    if state.campaign != "galar" or not state.profile:
        reason = "wrong_campaign"
    elif where != COURT:
        reason = "wrong_site"
    elif arrival != ArrivalFixture(FIXTURE_ENV,state.profile,PHASE,EXPECTED_VISITS,MEETING,7001,COURT):
        reason = "missing_ordered_leon_meeting_and_return"
    elif any(type(x) is not InitialReceipt or x.profile != state.profile or x.slot != OFFER_SLOT
             for x in state.receipts):
        reason = "unverified_slot_receipt"
    elif state.receipts:
        reason = "already_granted"
    elif type(choice) is not str or choice not in CHOICES or confirmed is not True:
        reason = "not_confirmed"
    elif len(state.party) >= 6:
        reason = "party_full"
    if reason:
        return reason,state
    receipt = InitialReceipt(state.profile,OFFER_SLOT,choice,len(state.party))
    mon = (choice,5)
    return "granted_fixture_only",replace(state,party=(*state.party,mon),receipts=(receipt,))
