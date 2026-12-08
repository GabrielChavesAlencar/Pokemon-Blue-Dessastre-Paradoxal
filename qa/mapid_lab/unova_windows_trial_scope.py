"""Exact Windows test scope for bringing Unova into the existing MapID setup.

This preflight does not enable an incomplete campaign or change legacy save data.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path

OLD = "f3478411d201845aef046e8bb6458221bd2cb8c8b1833587f3b0929713b5427e"
OPENING_SCOPE = "ed694ccdb277452c042b06e7a0414ed19acd81d5944490809d00bc200e48cdad"
RESERVED_ROUTE_2 = 4047
ELM = 1074
BIANCA = 4078
NPC = 9077
OPTION = "WINDOWS_MAPID_UNOVA_ISOLATED_TRIAL_V1"
ROUTE2_OPTION = "WINDOWS_MAPID_UNOVA_ISOLATED_ROUTE2_V1"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def fingerprint(ids):
    return sha256(",".join(map(str,sorted(ids))).encode("ascii")).hexdigest()


@dataclass(frozen=True)
class Scope:
    ids: tuple
    native_compilation_required: bool = True
    campaign_available: bool = False
    publishable: bool = False


def plan(before, indexed, physical, *, opt_in):
    require(opt_in == OPTION, "regular Windows profile may not opt in implicitly")
    for ids in (before, indexed, physical):
        require(all(type(mid) is int and 1 <= mid <= 10000 for mid in ids) and len(ids) == len(set(ids)),
                "noncanonical MapID inventory")
    b, i, p = map(set,(before,indexed,physical))
    require(len(b)==991 and ELM in b and fingerprint(b-{ELM})==OLD, "MapID Windows consolidated baseline drifted")
    require(i == p == b|{BIANCA} and BIANCA not in b and RESERVED_ROUTE_2 not in i
            and {NPC,ELM,*range(4000,4007)} <= b and fingerprint(i)==OPENING_SCOPE,
            "wrong first Windows candidate, or foreign IDs inserted")
    return Scope(tuple(sorted(i)))


def plan_route2(before, indexed, physical, *, opt_in):
    require(opt_in==ROUTE2_OPTION, "Route 2 native test requires its own explicit opt-in")
    for ids in (indexed,physical):
        require(all(type(mid) is int and 1<=mid<=10000 for mid in ids) and len(ids)==len(set(ids)),
                "noncanonical Route 2 inventory")
    i,p=map(set,(indexed,physical))
    require(i==p and RESERVED_ROUTE_2 in i and len(i)==993, "Route 2 index and physical maps differ")
    prior=i-{RESERVED_ROUTE_2}
    plan(before,prior,prior,opt_in=OPTION)
    return Scope(tuple(sorted(i)))


def baseline(root):
    k = json.loads((root/"qa/mapid_lab/kanto_remap_candidate.json").read_bytes())
    d = json.loads((root/"qa/mapid_lab/decades_9000_source.json").read_bytes())
    return {x["candidate_id"] for x in [*k["maps"].values(),
           *k["supplements"]["k06_celadon_services"]["maps"].values()]} | {9000+int(x) for x in d["maps"]} | {
           ELM,*range(1000,1074),*range(2000,2211),*range(3000,3144),*range(4000,4007),*range(5000,5165)}


def proof(root):
    b = baseline(root)
    good = b|{BIANCA}
    selected = plan(b,good,good,opt_in=OPTION)
    invalid = [(b,b,b,OPTION),(b,good,b,OPTION),(b,good|{4047},good|{4047},OPTION),
               (b,good-{NPC}|{8990},good-{NPC}|{8990},OPTION),
               (b-{NPC}|{8990},good,good,OPTION),(b,good,good,None)]
    for args in invalid:
        try:
            plan(*args[:3],opt_in=args[3])
        except ValueError:
            continue
        raise ValueError("negative control admitted a foreign or implicit profile")
    require(len(selected.ids)==992 and selected.native_compilation_required and not selected.campaign_available
            and not selected.publishable,"preflight overstates delivery")
    route=good|{RESERVED_ROUTE_2}
    require(len(plan_route2(b,route,route,opt_in=ROUTE2_OPTION).ids)==993,"wrong Route 2 test count")
    for idx,physical,permit in ((good,good,ROUTE2_OPTION),(route,good,ROUTE2_OPTION),
                                (route-{NPC}|{8990},route-{NPC}|{8990},ROUTE2_OPTION),
                                (route,route,OPTION)):
        try:
            plan_route2(b,idx,physical,opt_in=permit)
        except ValueError:
            continue
        raise ValueError("Route 2 scope admitted an unverified or incomplete candidate")
    print("UNOVA_WINDOWS_FIRST_SCOPE_OK baseline=991 candidate=992 rejected=6 native=false campaign=false")
    print("UNOVA_WINDOWS_ROUTE2_SCOPE_OK baseline=992 candidate=993 rejected=4 native=false campaign=false")


if __name__=="__main__":
    proof(Path.cwd())
