"""Audit installed item sources, then create only a separate QA payload."""
from hashlib import sha256
import re
import os
from pathlib import Path
import sys

from dry_overlay import BASE_INDEX
from viola_policy_trial import direct,need

KEY="BLUE_KALOS_TM_INFESTATION"
ACCEPTED="KALOS_VIOLA_GYM_POLICY_NATIVE_OK:AUTHORED_SPECIES_BUG_ONCE_TM83_UNCHANGED"
FRAGMENT=re.compile(r"items(?:_[^.]+)?\.txt\Z",re.I)
# Exact upstream reference archives, not consumed by the root item PBS
# compiler or the plugins' explicit PBS/Plugins fragments.
ARCHIVES=frozenset(("Gen 5 backup","Gen 6 backup","Gen 7 backup","Gen 8 backup",
                    "Gen 9 backup","Shadow Pokémon backup"))
HEAD=re.compile(r"^\s*\[([A-Z0-9_]+)\]\s*(?:#.*)?$",re.I)
MOVE=re.compile(r"^\s*Move\s*=\s*([A-Z0-9_]+)\s*(?:#.*)?$",re.I)


def audit(root):
    raw=direct(root,"Data/MapInfos.rxdata").read_bytes()
    need(sha256(raw).hexdigest()==BASE_INDEX,"Different base recipe")
    pbs=root/"PBS"
    need(pbs.is_dir() and pbs.resolve()==pbs,"PBS directory outside original base")
    records,scope,archival,seen=[],[],[],set()
    def bad_walk(err):
        raise err
    candidates=[]
    for current,dirs,files in os.walk(pbs,followlinks=False,onerror=bad_walk):
        directory=Path(current)
        for name in dirs:
            child=directory/name
            need(child.resolve()==child and not child.is_symlink() and
                 not (getattr(child.lstat(),"st_file_attributes",0) & 0x400),"Unverified PBS directory: "+str(child))
        candidates.extend(directory/name for name in files if FRAGMENT.fullmatch(name))
    for candidate in sorted(candidates):
        path=candidate.relative_to(root)
        folded=path.as_posix().casefold()
        need(folded not in seen,"Ambiguous item fragment: "+str(path))
        seen.add(folded)
        data=direct(root,path).read_bytes().decode("utf-8-sig")
        archived=len(path.parts)>2 and path.parts[1] in ARCHIVES
        need(archived or len(path.parts)==2 or path.parts[1]=="Plugins",
             "Unclassified item fragment (could be active): "+str(path))
        (archival if archived else scope).append(path.as_posix())
        current=None
        moves=set()
        for i,line in enumerate(data.splitlines(),1):
            match=HEAD.fullmatch(line)
            if match:
                current=match[1].upper()
                need(current!=KEY,"Namespaced ID already present in "+str(path))
                moves=set()
                continue
            need(not line.lstrip().startswith("["),"Unclassified item header in "+str(path)+":"+str(i))
            if not re.match(r"^\s*Move\s*=",line,re.I):
                continue
            need(current is not None,"Item Move before a recognized section")
            match=MOVE.fullmatch(line)
            need(match is not None,"Unclassified item Move in "+str(path)+":"+str(i))
            move=match[1].upper()
            need(not moves,"Ambiguous multiple Move fields in "+str(path)+":"+str(i))
            moves.add(move)
            records.append((path.as_posix(),current,move,archived))
    need("PBS/items.txt" in scope,"Missing root native item PBS")
    findings=[(p,k) for p,k,m,archived in records if m=="INFESTATION" and not archived]
    need(not findings,"Existing Infestation item source: "+str(findings))
    tm83s={(p,m) for p,k,m,archived in records if k=="TM83" and not archived}
    need(("PBS/items.txt","BULLDOZE") in tm83s and
         all(m=="BULLDOZE" for p,m in tm83s),"Shared TM83 source no longer uniformly Bulldoze")
    print(f"KALOS_INFESTATION_SOURCE_AUDIT_ONLY:{len(scope)} active fragments, {len(archival)} official backup fragments; no active Infestation or draft key",
          flush=True)
    for rel,k,move,archived in records:
        if archived and move=="INFESTATION":
            print(f"KALOS_INFESTATION_ARCHIVED_ONLY:{rel}:{k}",flush=True)
    return scope+archival


def prepare(base,old,new,qa):
    base,old,qa=(p.resolve(strict=True) for p in (base,old,qa))
    new=new.absolute()
    need(base.name=="BlueFontes" and old.name=="kalos-viola-policy-overlay" and
         qa.name=="kalos-r17-native-dry-tools" and new.name=="kalos-viola-item-overlay" and
         base.parent==old.parent==qa.parent==new.parent and not new.exists(),"Not a detached draft scope")
    audit(base)
    need(direct(old,"native-proof.txt").read_text("ascii")==ACCEPTED,"Policy proof is not green")
    payload=("MapInfos.rxdata","Map297.rxdata","Map298.rxdata","Map299.rxdata",
             "PBS/trainers_kalos_opening.txt","PBS/trainer_types_kalos_opening.txt",
             "KalosOpeningBattle.rb","KalosOpeningStory.rb")
    files={p:direct(old,p).read_bytes() for p in payload}
    for p in ("items_kalos_infestation_draft.txt","KalosInfestationRewardDraft.rb"):
        files[p]=direct(qa,p).read_bytes()
    new.mkdir()
    (new/"PBS").mkdir()
    for rel,data in files.items():
        (new/rel).write_bytes(data)
    print("KALOS_INFESTATION_DETACHED_DRAFT_ONLY",flush=True)


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--audit":
        audit(Path(sys.argv[2]).resolve(strict=True))
    else:
        prepare(*map(Path,sys.argv[1:]))
