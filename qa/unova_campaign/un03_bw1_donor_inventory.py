"""Metadata and PBS census of the pinned donor; no copying maps, assets or trainer parties."""
from collections import Counter
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from source_inventory import git_blob, require
from un01_rollout_readiness import DIRS, REVISION
from un03_striaton_story_preflight import audit

TARGETS={"CHILI","CILAN","CRESS","FENNEL"}
GROUP=re.compile(r"(?:^|[^A-Z])(?:CHILI|CILAN|CRESS|FENNEL)(?:[^A-Z]|$)",re.I)
EVENTS=re.compile(r"RUNNING[ _-]*SHOES|DREAM[ _-]*MIST|C[ _-]*GEAR",re.I)
AREA=re.compile(r"STRIATON|DREAMYARD",re.I)
HEADER=re.compile(r"^\s*\[([^\]\r\n]+)\]\s*(?:#.*)?$",re.M)
PINNED_TRAINERS={"trainers.txt":"6a4ef92b4477c0980276710bfb02b3316c77fc9b",
                 "trainers_battle_mode.txt":"f074b22ca885b26fbdb96485be1b7623264876fd",
                 "trainers_story_mode.txt":"c571b61202e53b47e792fbec5800a31eabfe3854"}
# Pinned browse receipts refer to this Git tree, not to runtime event ownership.

def provenance(label):
    u=label.upper()
    if re.search(r"(?:^|_)B2W2(?:_|$)",u):
        return "B2W2_LABEL_NOT_ELIGIBLE"
    if re.search(r"(?:^|_)(?:B1W1|BW1)(?:_|$)",u):
        return "BW1_LABEL_REQUIRES_EVENT_AND_RIGHTS"
    return "NAME_ONLY_UNPROVEN"

def sections(content):
    heads=list(HEADER.finditer(content))
    for i,m in enumerate(heads):
        yield m[1],content[m.end():heads[i+1].start() if i+1<len(heads) else len(content)]

def trainer_hits(content):
    result=Counter()
    for head,_ in sections(content):
        tokens=[p.strip().upper() for p in head.split(",")]
        if not tokens:
            continue
        ident=tokens[0]
        named=bool(set(tokens[1:])&TARGETS)
        if GROUP.search(ident) or named:
            result[(ident,provenance(ident))]+=1
    return [{"trainer_type":k[0],"classification":k[1],"section_count":v} for k,v in sorted(result.items())]

def item_hits(content):
    cut=[]
    useful=[]
    for head,body in sections(content):
        if re.search(r"^\s*Move\s*=\s*CUT\s*$",body,re.M|re.I):
            use=re.search(r"^\s*FieldUse\s*=\s*([^\r\n#]+)",body,re.M|re.I)
            cut.append({"pbs_id":head,"field_use":use[1].strip() if use else None,"proves_bw1_pickup":False})
        matching=[x for x in (head,*[y.split("=",1)[1].strip() for y in body.splitlines()
                                   if re.match(r"^\s*Name\s*=",y,re.I)]) if EVENTS.search(x)]
        if matching:
            useful.append(head)
    return cut,useful

def git_reader(folder):
    def git(*args):
        return subprocess.check_output(["git","-C",str(folder),*args],timeout=40)
    require(git("rev-parse","FETCH_HEAD").decode().strip()==REVISION,"wrong donor revision")
    def tree(path):
        meta=git("ls-tree","-z",f"FETCH_HEAD:{path}").decode("utf-8")
        rows={}
        for entry in filter(None,meta.split("\0")):
            header,name=entry.split("\t",1)
            mode,kind,blob=header.split()
            if kind=="blob":
                require(name not in rows,"duplicate donor entry")
                rows[name]=blob
        return rows
    def read(path,blob):
        raw=git("show",f"FETCH_HEAD:{path}")
        require(0<len(raw)<=3_000_000 and git_blob(raw)==blob,"unexpected donor blob: "+path)
        return raw.decode("utf-8-sig")
    return git,tree,read

def inventory(folder):
    gate=audit()
    git,tree,read=git_reader(folder)
    pbs=tree("PBS")
    types=sorted(p for p in pbs if re.fullmatch(r"trainer_types(?:_.*)?\.txt",p))
    trainers=sorted(p for p in pbs if re.fullmatch(r"trainers(?:_.*)?\.txt",p))
    items=sorted(p for p in pbs if re.fullmatch(r"items(?:_.*)?\.txt",p))
    require({p:pbs[p] for p in trainers}==PINNED_TRAINERS and len(types)==2 and len(items)==25,
            "PBS file coverage changed; inspect new sources")
    type_hits={p:trainer_hits(read("PBS/"+p,pbs[p])) for p in types}
    roster_hits={p:trainer_hits(read("PBS/"+p,pbs[p])) for p in trainers}
    candidates=[]
    cut=[]
    for p in items:
        cut_rows,event_rows=item_hits(read("PBS/"+p,pbs[p]))
        cut.extend({"file":p,**row} for row in cut_rows)
        candidates.extend({"file":p,"pbs_id":name,"proves_bw1_event":False} for name in event_rows)
    arts={}
    for name,tree_id in DIRS.items():
        require(git("rev-parse","FETCH_HEAD:Graphics/"+name).decode().strip()==tree_id,"art tree pin changed")
        arts[name]=[{"file":n,"git_blob":sha,"classification":provenance(Path(n).stem)}
                    for n,sha in sorted(tree("Graphics/"+name).items()) if GROUP.search(n)]
    meta=read("PBS/map_metadata.txt",pbs["map_metadata.txt"])
    area_hits=sum(1 for line in meta.splitlines() if AREA.search(line))
    return {**gate,"scope":"PBS_AND_GIT_ASSET_FILENAMES_NOT_NATIVE_EVENT_AUDIT",
            "donor_revision":REVISION,"trainer_type_pbs_count":len(types),"trainer_roster_pbs_count":len(trainers),
            "item_pbs_count":len(items),"matching_type_sections":type_hits,"matching_roster_sections":roster_hits,
            "candidate_art_labels":arts,"matching_area_lines_in_pbs":area_hits,"cut_move_item_definitions":cut,
            "event_named_item_candidates":candidates,"bw1_first_gym_trainers_accepted":0,
            "running_shoes_event_verified":False,"cut_pickup_event_verified":False,"dream_mist_event_verified":False,
            "c_gear_event_verified":False,"imported_assets":0,"imported_teams":0,"native_events_read":False}

if __name__=="__main__":
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    folder=Path(sys.argv[1]).resolve(strict=True)
    require(folder==runner/"blue-unova-rights-tree" and os.getenv("GITHUB_ACTIONS")=="true"
            and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified"
            and os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
            "metadata-only Unova audit runner")
    print("UNOVA_UN03_BW1_DONOR_EVIDENCE_CENSUS_ONLY",json.dumps(inventory(folder),sort_keys=True))
