"""Rebind just the exact Unova trial ledger, preserving all regional start hooks."""
import json
import re

from qa.mapid_lab.unova_windows_trial_scope import plan, require

MODULE=b"module BlueMapIDRegionalPrologue\n"
CURRENT=b"    idx.is_a?(Hash) && idx.size == 991 && idx.keys.sort == IDS"
REBOUND=(b"    idx.is_a?(Hash) && idx.size == IDS.length && "
         b"idx.keys.all? { |id| id.is_a?(Integer) } && idx.keys.sort == IDS")
CALL=b"BlueMapIDRegionalPrologue.exact_world?(index)"
IDS=re.compile(rb"(?m)^  IDS = (\[[0-9, ]+\])\.freeze$")
METHODS=("lab_johto_points","lab_hoenn_points","sinnoh_points","unova_points","kalos_points")


def rebind_windows_provider(start, travel, before, indexed, physical, *, opt_in):
    scope=plan(before,indexed,physical,opt_in=opt_in)
    require(start.count(MODULE)==1 and travel.count(CALL)==5 and
            b"index.is_a?(Hash) && index.size == 990" not in travel and
            all(len(re.findall(rb"(?m)^  def self\."+name.encode()+rb"\b",travel))==1 for name in METHODS),
            "regional travel binding differs from the installed Windows recipe")
    begin=start.index(MODULE)
    body=start[begin:]
    hits=list(IDS.finditer(body))
    require(len(hits)==1 and body.count(CURRENT)==1 and REBOUND not in body and
            body.count(b"  def self.exact_world?(idx)\n")==1 and
            body.count(b"  def self.verified_spawn(region)\n")==1 and
            body.count(b"BlueMapIDHoennPhysicalRelease.ready?")==1 and
            body.count(b"BlueJohtoElmMapIDPrologue.register(1074")==1,
            "the existing physical-start provider is not the reviewed Windows shape")
    old=hits[0]
    require(json.loads(old[1])==sorted(before),"provider was not bound to the exact 991 map ledger")
    new=b"  IDS = "+str(list(scope.ids)).encode("ascii")+b".freeze"
    updated=body[:old.start()]+new+body[old.end():]
    updated=updated.replace(CURRENT,REBOUND,1)
    require(updated.count(new)==1 and updated.count(REBOUND)==1 and
            updated.replace(REBOUND,CURRENT,1).replace(new,old[0],1)==body,
            "provider delta would modify unrelated Windows behavior")
    return start[:begin]+updated
