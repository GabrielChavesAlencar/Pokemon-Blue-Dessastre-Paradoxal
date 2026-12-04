"""Detached seed and outcome-consumer contract; never patches or runs a game."""
from dataclasses import dataclass,replace
from hashlib import sha1
import argparse
import json
from pathlib import Path
import re
import struct

import alola_hau01_gate as gate
import alola_route01_stage as route

HERE=Path(__file__).resolve().parent
TYPE="ALOLAN_USUM_HAU"
MATCH=gate.MATCH
COMMIT="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
ROLES={
    "walking":("Graphics/Characters/NPC_USUM_Hau.png","2b75a16b324c7c8b71e94c412dad19d780407381",7731),
    "battle":("Graphics/Trainers/ALOLAN_USUM_HAU.png","a0f2c19bef92e3d910dce4d18ea0640d123beb2e",2419),
    "types":("PBS/trainer_types_CTPBS.txt","efe1085d4e5d8195bac3f3b8be1eb90ad41563ba",84462)
}
PLACE={"actor_slot":2,"actor":[8,5],"approach":[7,5],"player_faces":6,"actor_faces":4,
       "iki_cap":[7,0],"outskirts_cap":[33,24],"reserved_seam_slot":1}
TRAINER="BlueQA Alola Route 1 Hau"
SEED_PROFILES={"ROWLET":0,"LITTEN":1,"POPPLIO":2}
need=gate.need


def config():
    d=json.loads((HERE/"alola_hau_seed_contract.json").read_text(encoding="utf8"))
    need(d["schema"]==1 and d["scope"]=="fixture_seed_only" and d["source_revision"]==COMMIT
         and d["map_id"]==6010 and d["key"]==MATCH and d["type_key"]==TYPE
         and d["scratch_trainer_name"]==TRAINER and d["placement"]==PLACE,
         "seed scope or stock provenance changed")
    need(all(d[k] is False for k in ("materialize","enable_actor_event","enable_transfer","write_save")),
         "this detached contract cannot enable or persist anything")
    need({k:(v["path"],v["blob_sha1"],v["size"]) for k,v in d["roles"].items()}==ROLES,
         "unpinned asset or placeholder")
    return d


def verify_gate_and_placement(d, actor_ids=()):
    need(d["placement"]==PLACE and all(d.get(k) is False for k in
         ("materialize","enable_actor_event","enable_transfer","write_save")),
         "placement scope is not the exact disabled seed")
    gate.verify_spec(*gate.specs())
    route_doc,owner=route.layout()
    tiles,blocked,path=route.terrain(route_doc)
    route.verify(route_doc,tiles,blocked,path)
    a=tuple(PLACE["actor"])
    p=tuple(PLACE["approach"])
    ids=set(actor_ids)
    need(owner==276 and route_doc["id"]==d["map_id"] and route_doc["key"]==gate.SCOPE["source_key"]
         and PLACE["approach"]==route_doc["anchors"]["hau_battle_approach"]
         and p in path and a in path and not ({p,a}&blocked)
         and a==(p[0]+1,p[1])
         and tuple(PLACE["iki_cap"]) in blocked and tuple(PLACE["outskirts_cap"]) in blocked,
         "candidate cannot be approached with both destinations still sealed")
    need(PLACE["actor_slot"] != PLACE["reserved_seam_slot"]
         and PLACE["actor_slot"] not in ids and ids <= {PLACE["reserved_seam_slot"]},
         "occupied actor slot or foreign event: leave source untouched")
    return True


def git_blob(raw):
    return sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest()


@dataclass(frozen=True)
class StockEvidence:
    revision: str
    identities: tuple[tuple[str,str],...]
    dimensions: tuple[tuple[str,int,int],...]


def verify_stock(stock):
    """Digest stock files already used by this build. Does not copy assets."""
    shape=[]
    for k,(name,digest,size) in ROLES.items():
        raw=stock.get(name,b"")
        need(type(raw) is bytes and len(raw)==size and git_blob(raw)==digest,
             f"unverified pinned stock asset: {k}")
        if k=="types":
            content=raw.decode("utf-8-sig")
            need(len(re.findall(r"^\[ALOLAN_USUM_HAU\]\s*$",content,re.M))==1,
                 "missing or ambiguous stock trainer type")
        else:
            need(raw.startswith(b"\x89PNG\r\n\x1a\n") and raw[12:16]==b"IHDR","not the stock PNG")
            w,h=struct.unpack_from(">II",raw,16)
            need(0<w<=512 and 0<h<=512 and (k!="walking" or (w%4==0 and h%4==0)),
                 "walking sheet layout or battle portrait dimensions are wrong")
            shape.append((k,w,h))
    return StockEvidence(COMMIT,tuple((k,v[1]) for k,v in ROLES.items()),tuple(shape))


def seed_spec(d, stock, starter, actor_ids=()):
    """Descriptor only. No actual RPG::Event, PBS record, or activation flag."""
    verify_gate_and_placement(d,actor_ids)
    evidence=verify_stock(stock)
    need(starter in SEED_PROFILES,"no unpinned alternate trainer")
    return {
        "key":MATCH,"map_id":6010,"slot":PLACE["actor_slot"],"actor":tuple(PLACE["actor"]),
        "approach":tuple(PLACE["approach"]),"walking_asset":ROLES["walking"][0],
        "battle_asset":ROLES["battle"][0],"trainer_type":TYPE,"trainer_name":TRAINER,
        "trainer_version":SEED_PROFILES[starter],"party_fingerprint":gate.PINNED[starter],
        "source_evidence":evidence,"materialize":False,"event_commands":(),
        "engine_can_lose_required":True,
    }


@dataclass(frozen=True)
class Match:
    """Ephemeral scope; battle object identity deliberately not parsed from a save."""
    attempt: gate.BattleToken
    trainer: tuple
    battle_object: object
    core_decision: int|None=None
    callback_decision: int|None=None
    poisoned: bool=False


def begin_sheet(trial, battle_object, owner, *, live_battle_hook, can_lose):
    """Called by a future local observer after witnessing actual battle start."""
    need(trial.pending is not None and not trial.eligible_only_in_fixture and
         battle_object is not None and live_battle_hook is True and can_lose is True,
         "no exact live battle start or loss policy")
    expected=(TYPE,TRAINER,SEED_PROFILES[trial.starter],gate.PINNED[trial.starter],6010,2)
    need(type(owner) is tuple and owner==expected,"battle identity, roster, owner map or actor slot changed")
    return Match(trial.pending,expected,battle_object)


def observe_end(w, battle_object, raw, *, can_lose):
    """Capture on_end_battle for the same battle; do not trust an unrelated callback."""
    if w.poisoned or can_lose is not True or battle_object is not w.battle_object or type(raw) is not int:
        return replace(w,poisoned=True)
    if w.callback_decision is not None:
        return replace(w,poisoned=True)
    return replace(w,callback_decision=raw)


def observe_core_return(w, battle_object, raw):
    """Ordinary TrainerBattle.start's Boolean and skip_battle's bare 1 are insufficient."""
    if w.poisoned or w.callback_decision is None or battle_object is not w.battle_object \
            or type(raw) is not int or w.core_decision is not None or raw!=w.callback_decision:
        return replace(w,poisoned=True)
    return replace(w,core_decision=raw)


def adjudicate(trial,w):
    if w.poisoned or w.attempt!=trial.pending or type(w.core_decision) is not int or \
            w.core_decision!=w.callback_decision or w.core_decision not in (1,2):
        return trial
    fixture_result="win" if w.core_decision==1 else "loss"
    after=gate.resolve(trial,gate.Outcome(w.attempt,fixture_result,True))
    need(not after.map_materialized and not after.grants_badge,"fixture violated isolation")
    return after


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--stock-dir",type=Path,required=True,help="Local scratch directory already holding the three pinned upstream files")
    p=a.parse_args()
    root=p.stock_dir.resolve(strict=True)
    stock={}
    for path,_,_ in ROLES.values():
        f=root/path
        need(not f.is_symlink() and f.resolve().is_relative_to(root),"outside pinned read-only stock directory")
        stock[path]=f.read_bytes()
    d=config()
    profile=seed_spec(d,stock,"ROWLET")
    print("MAPID_ALOLA_AP06C_HAU_SEED_ASSETS_VERIFIED",profile["source_evidence"].dimensions)
    print("MAPID_ALOLA_AP06C_HAU_ACTOR_CONTRACT_ONLY actor=map6010,8,5 slot=2 enabled=0")


if __name__=="__main__":
    main()
