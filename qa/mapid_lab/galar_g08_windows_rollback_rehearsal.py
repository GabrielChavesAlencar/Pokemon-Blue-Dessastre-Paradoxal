"""G08 reversible package rehearsal in hosted disposable scratch only.

Consume the existing staged-delta manifest, pin every changed and protected
byte, apply only to a scratch overlay, then reverse its exact delta. Never
install, launch, read a save, use the user's device, or publish a package.
"""
import json,os,re,shutil,tempfile
from pathlib import Path
from galar_g08_windows_candidate_gate import SHARED_CATALOGS,ASSET,SCRIPT,digest,hex64,valid_rel
from galar_g08_windows_scratch_stage import exact_file,inside,require,sha_file

PROTECTED_MAP=re.compile(r"Data/Map([0-9]{3,4})\.rxdata\Z")
GALAR_MAP=re.compile(r"Data/Map7[0-9]{3}\.rxdata\Z")
PROOF="galar-windows-candidate-proof.json"
REPORT="galar-windows-rollback-rehearsal.json"

def simple(scope):
    # Any unexpected files (even valid RPGXP files) are outside this exact
    # component and must not be copied into a package or a rollback.
    if not scope.exists():
        return set()
    require(scope.is_dir() and not scope.is_symlink(),"stage role is not a safe local directory")
    result=set()
    for r in scope.rglob("*"):
        require(not r.is_symlink(),"unexpected symlink in staged role")
        if r.is_dir():
            continue
        require(r.is_file(),"unexpected staged file kind")
        result.add(r.relative_to(scope).as_posix())
    return result

def supported(path):
    return valid_rel(path) and (path in SHARED_CATALOGS or GALAR_MAP.fullmatch(path) or SCRIPT.fullmatch(path) or ASSET.fullmatch(path)) and not any(
        word in path.casefold() for word in ("save","backup","game.exe","game.ini","game.rgss"))

def file_hash(root,path):
    return sha_file(exact_file(root,path))

def protected_files(base,items):
    require(isinstance(items,dict) and len(items)>0,"require untouched exact regional map witnesses")
    require(all(isinstance(k,str) and (m:=PROTECTED_MAP.fullmatch(k)) and not 7000<=int(m[1])<8000 and hex64(v)
                for k,v in items.items()),"protect only exact non-Galar map binaries, never a save")
    data={k:file_hash(base,k) for k in items}
    require(data==items,"a protected map changed from the approved base")
    return data

def copy(src,dst,expected):
    dst.parent.mkdir(parents=True,exist_ok=True)
    require(not dst.exists() and not dst.is_symlink(),"shadow output occupied")
    shutil.copyfile(src,dst)
    require(sha_file(dst)==expected,"copied shadow payload changed")

def rehearse(*,plan,base_root,staged_root,protected,output):
    require(os.getenv("GITHUB_ACTIONS")=="true" and bool(os.getenv("RUNNER_TEMP")),
            "hosted temporary proof only")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base,staged,out=[inside(root,Path(v)) for v in (base_root,staged_root,output)]
    require(base.is_dir() and staged.is_dir() and out.parent.is_dir() and not out.exists() and
            all(not x.is_relative_to(y) for x in (base,staged,out) for y in (base,staged,out) if x!=y) and
            len({base,staged,out})==3,"rehearsal cannot overlap a base or stage")
    require(isinstance(plan,dict) and plan.get("scope")=="galar" and plan.get("platform")=="MapID-Windows" and
        plan.get("programming_plan_only") is True and plan.get("install_enabled") is False and
        plan.get("release_enabled") is False and plan.get("save_files_touched") is False and
        not plan.get("unavailable_digests") and
        plan.get("plan_sha256")==digest({k:v for k,v in plan.items() if k!="plan_sha256"}),"candidate plan is not sealed")
    changed=plan.get("changed")
    rollback=plan.get("rollback")
    require(isinstance(changed,dict) and changed and isinstance(rollback,dict) and changed.keys()==rollback.keys() and
       all(supported(path) for path in changed) and len({k.casefold() for k in changed})==len(changed),
       "malformed or unsafe candidate inventory")
    require(isinstance(protected,dict) and not changed.keys()&protected.keys(),"protected map in delta")
    base_proof=protected_files(base,protected)
    packet=exact_file(staged,PROOF)
    require(packet.stat().st_size<=8192,"scratch receipt exceeds bound")
    receipt=json.loads(packet.read_bytes())
    require(isinstance(receipt,dict) and receipt.get("plan_sha256")==plan["plan_sha256"] and
        receipt.get("files")==len(changed) and receipt.get("isolated") is True and
        all(receipt.get(k) is False for k in ("base_changed","installed","published","user_saves_touched")),"not the verified detached stage")
    old_paths={path for path,row in changed.items() if isinstance(row,dict) and row.get("before") is not None}
    require(receipt.get("restore_preimages")==len(old_paths) and
        {p.name for p in staged.iterdir()}==({"candidate",PROOF}|({"rollback"} if old_paths else set())),
        "staged roots differ from the exact proof inventory")
    require(simple(staged/"candidate")==changed.keys() and simple(staged/"rollback")==old_paths,
        "unexpected stage or rollback file")
    witnesses={}
    for path,row in sorted(changed.items()):
        require(isinstance(row,dict) and set(row)=={"before","after","bytes","phase"} and
          (row["before"] is None or hex64(row["before"])) and hex64(row["after"]) and
          type(row["bytes"]) is int and row["bytes"]>0 and row["before"]!=row["after"] and
          rollback[path]=={"restore_sha256":row["before"],"expected_candidate":row["after"]},
          "bad rollback row or same-file no-op")
        new=exact_file(staged/"candidate",path)
        require(new.stat().st_size==row["bytes"] and sha_file(new)==row["after"],"candidate bytes are not what was approved")
        old=None
        if row["before"] is not None:
            old=exact_file(staged/"rollback",path)
            require(sha_file(old)==row["before"] and file_hash(base,path)==row["before"],
                 "rollback payload or installed-base preimage changed")
        else:
            require(not (base/path).exists() and not (base/path).is_symlink(),"new file is already occupied before rehearsal")
        witnesses[path]=(new,old)
    work=Path(tempfile.mkdtemp(prefix=".g08-rehearsal-",dir=out.parent))
    try:
        shadow=work/"shadow"
        shadow.mkdir()
        for path,(new,old) in witnesses.items():
            copy(new,shadow/path,changed[path]["after"])
        require(simple(shadow)==changed.keys(),"unexpected shadow paths")
        forward={p:file_hash(shadow,p) for p in changed}
        for path,(new,old) in witnesses.items():
            current=exact_file(shadow,path)
            row=changed[path]
            require(sha_file(current)==row["after"],"shadow forward bytes no longer match inverse")
            if old is None:
                current.unlink()
                require(not current.exists(),"new file still present after rewind")
            else:
                pending=current.with_name(current.name+".g08-rewind")
                copy(old,pending,row["before"])
                pending.replace(current)
        require(simple(shadow)==old_paths,"reversed shadow has unexpected files")
        restored={p:file_hash(shadow,p) for p in old_paths}
        require(restored=={p:changed[p]["before"] for p in old_paths} and
            restored=={p:file_hash(base,p) for p in old_paths} and protected_files(base,protected)==base_proof,
            "reversed files or unrelated regional map changed")
        result={"plan_sha256":plan["plan_sha256"],"staged_input_receipt_sha256":sha_file(packet),
          "forward_sha256":digest(forward),"rollback_sha256":digest(restored),"protected_sha256":digest(base_proof),
          "applied_in_shadow":len(forward),"restored_preimages":len(restored),
          "removed_new":len(changed)-len(old_paths),"protected_maps":len(base_proof),
          "native":False,"installer":False,"installed":False,"published":False,"user_saves_touched":False}
        release=work/"proof";release.mkdir()
        (release/REPORT).write_text(json.dumps(result,sort_keys=True)+"\n",encoding="utf-8")
        require(not out.exists() and not out.is_symlink(),"proof output became occupied")
        release.rename(out)
        return result
    finally:
        shutil.rmtree(work)
