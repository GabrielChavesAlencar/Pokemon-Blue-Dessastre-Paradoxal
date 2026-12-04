"""AP06b detached Hau progression contract. No trainer/map/save adapter."""
from dataclasses import dataclass,replace
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
MATCH="alola:usum:route_01:first_hau"
EDITIONS=("ULTRA_SUN","ULTRA_MOON")
PINNED={
    "ROWLET":("POPPLIO",5,"female","TORRENT",None,("POUND","WATERGUN","GROWL")),
    "LITTEN":("ROWLET",5,"male","OVERGROW",None,("TACKLE","LEAFAGE","GROWL")),
    "POPPLIO":("LITTEN",5,"male","BLAZE",None,("SCRATCH","EMBER","GROWL")),
}
SCOPE={"map_id":6010,"source_key":"alola:usum:route_01","native_approach":[7,5],
       "locked_exit":[7,1],"external_cap":[7,0],"prospective_iki_map":6000}
QA_KEY=re.compile(r"qa-[a-z0-9]{8,48}\Z")


def need(ok,message):
    if not ok:
        raise ValueError(message)


def verify_spec(spec, route, topology, capsule):
    need(spec["schema"]==1 and spec["mode"]=="detached_qa_only" and spec["match_key"]==MATCH
         and tuple(spec["editions"])==EDITIONS and spec["scope"]==SCOPE,
         "only exact USUM Route 1 scope is audited")
    need(all(spec[key] is False for key in ("materialize","map_events","save_writes","runtime_reward")),
         "detached gate may not write anything or open the cap")
    need(spec["route1_gate"]=={
        "needs_starter_choice":True,"kukui_heals_after_accepting_before_battle":True,
        "declining_does_not_advance":True,"canonical_completed_outcomes":["win","loss"],
        "loss_blackout":False,"unconfirmed_outcomes":["draw"]},"campaign evidence differs")
    need(set(spec["teams"])==set(PINNED),"unverified roster alternative")
    for starter,t in spec["teams"].items():
        need(set(t)=={"species","level","gender","ability","item","moves"} and
             type(t["level"]) is int and
             (t["species"],t["level"],t["gender"],t["ability"],t["item"],tuple(t["moves"]))==PINNED[starter],
             f"unpinned first battle roster: {starter}")
    need(route["id"]==6010 and route["key"]==SCOPE["source_key"] and route["enabled_events"]==0
         and route["anchors"]["hau_battle_approach"]==SCOPE["native_approach"] and
         route["anchors"]["iki_stairs"]==SCOPE["locked_exit"],"first Hau approach changed")
    pair=[p for p in topology["closed_pairs"] if {e["id"] for e in p["edges"]}=={6000,6010}]
    need(len(pair)==1 and pair[0]["status"]=="sealed" and
         capsule["status"]=="inert_memory_only" and capsule["enabled_links"]==capsule["enabled_transfer_commands"]==0
         and capsule["campaign_gate"]=="pending_usum_first_hau_battle",
         "prior topology or capsule is no longer sealed")
    claim=next((e for e in capsule["claims"] if e["source_id"]==6010),{})
    need(next(e["stand"] for e in pair[0]["edges"] if e["id"]==6010)==SCOPE["locked_exit"]
         and claim.get("touch")==SCOPE["locked_exit"] and claim.get("outside")==SCOPE["external_cap"]
         and claim.get("destination_id")==SCOPE["prospective_iki_map"],
         "Iki gate no longer matches the audited anchor and cap")
    return PINNED.copy()


def specs():
    def open_json(n):
        return json.loads((HERE/n).read_text(encoding="utf8"))
    spec=open_json("alola_hau01_contract.json")
    return (spec,*[open_json(n) for n in ("alola_route01_layout.json",
                "alola_opening_topology.json","alola_route_link_capsule.json")])


@dataclass(frozen=True)
class BattleToken:
    session: str
    edition: str
    key: str
    nonce: str
    expected: tuple


@dataclass(frozen=True)
class Outcome:
    token: BattleToken
    result: str
    proved_terminal: bool


@dataclass(frozen=True)
class Trial:
    session: str
    edition: str
    starter: str
    pending: BattleToken|None = None
    seen_nonces: tuple[str,...] = ()
    outcome: str|None = None

    @property
    def eligible_only_in_fixture(self):
        return self.outcome in ("win","loss")

    @property
    def map_materialized(self):
        return False

    @property
    def grants_badge(self):
        return False


def start_qa(session,edition,starter):
    need(isinstance(session,str) and QA_KEY.fullmatch(session)
         and edition in EDITIONS and isinstance(starter,str) and starter in PINNED,
         "only synthetic USUM sessions and pinned starter choices")
    return Trial(session,edition,starter)


def choose(trial, *, accepted, nonce, map_id, pos):
    """Reserve an attempt after the player says yes; healing is separate in runtime."""
    need(type(accepted) is bool and map_id==6010 and tuple(pos)==tuple(SCOPE["native_approach"]),
         "unowned map, moved approach or ambiguous player choice")
    if not accepted or trial.eligible_only_in_fixture or trial.pending is not None:
        return trial
    need(isinstance(nonce,str) and QA_KEY.fullmatch(nonce) and nonce not in trial.seen_nonces,
         "missing or replayed synthetic attempt")
    token=BattleToken(trial.session,trial.edition,MATCH,nonce,PINNED[trial.starter])
    return replace(trial,pending=token,seen_nonces=trial.seen_nonces+(nonce,))


def resolve(trial, outcome):
    """Synthetic reducer, not an engine receipt or an authorization to materialize."""
    need(isinstance(outcome,Outcome),"result must be a synthetic terminal envelope")
    if trial.pending is None or outcome.token!=trial.pending or outcome.proved_terminal is not True:
        return trial
    if outcome.result in ("win","loss"):
        return replace(trial,pending=None,outcome=outcome.result)
    if outcome.result in ("draw","cancel","abort","escape"):
        # Do not model unsupported canonical outcomes as opening Iki. A later
        # native proof could clarify draws; current QA intentionally stays shut.
        return replace(trial,pending=None)
    return trial


def main():
    spec,route,topology,capsule=specs()
    table=verify_spec(spec,route,topology,capsule)
    for edition in EDITIONS:
        for starter in table:
            for result in ("win","loss"):
                t=start_qa("qa-session0001",edition,starter)
                pending=choose(t,accepted=True,nonce="qa-nonce000001",map_id=6010,pos=(7,5))
                after=resolve(pending,Outcome(pending.pending,result,True))
                need(after.eligible_only_in_fixture and not after.map_materialized and not after.grants_badge,
                     "fixture must not create map or badge side effect")
    print("MAPID_ALOLA_AP06B_HAU01_DETACHED_GATE_OK variants=3 editions=2 outcomes=win,loss materialized=0")


if __name__=="__main__":
    main()
