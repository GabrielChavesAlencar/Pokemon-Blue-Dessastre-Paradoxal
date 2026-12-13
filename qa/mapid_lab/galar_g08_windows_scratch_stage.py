"""Create a rollback-ready Galar delta only inside GitHub Actions scratch.

The base is read-only, never cloned wholesale. No game/save path or real
installer is touched. Just the already-authorized package-plan file set is
written, with hashes rechecked from bytes regardless of previous cache metadata.
"""
import hashlib,json,os,re,shutil,tempfile
from pathlib import Path
from galar_g08_windows_candidate_gate import ASSET,SCRIPT,SHARED_CATALOGS,digest,hex64,valid_rel

def require(ok,msg):
    if not ok:
        raise ValueError(msg)

def sha_file(path):
    h=hashlib.sha256()
    with path.open("rb") as file:
        while True:
            data=file.read(1024*1024)
            if not data:break
            h.update(data)
    return h.hexdigest()

def exact_file(root,relative):
    require(valid_rel(relative),"unsafe staged relative path")
    here=root
    parts=Path(relative).parts
    for i,name in enumerate(parts):
        here=here/name
        require(not here.is_symlink(),"symlink not allowed in staging inputs")
        if i<len(parts)-1:
            require(here.is_dir(),"staged path parent is missing")
    require(here.is_file() and here.resolve().is_relative_to(root),"staged input is not a regular pinned file")
    return here

def inside(root,path):
    require(path.is_absolute() and not path.is_symlink() and path==path.resolve() and
            path!=root and path.is_relative_to(root),"use an absolute child of hosted scratch")
    return path

def stage(*,plan,base_root,cache_root,output):
    require(os.getenv("GITHUB_ACTIONS")=="true" and bool(os.getenv("RUNNER_TEMP")),
            "only hosted, disposable Galar staging is allowed")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    base=inside(root,Path(base_root))
    cache=inside(root,Path(cache_root))
    out=inside(root,Path(output))
    require(base.is_dir() and cache.is_dir() and out.parent.is_dir() and not out.exists() and
            base!=cache and not out.is_relative_to(base) and not out.is_relative_to(cache) and
            not base.is_relative_to(cache) and not cache.is_relative_to(base),
            "staging must not overwrite any base/cache/output tree")
    require(isinstance(plan,dict) and plan.get("platform")=="MapID-Windows" and plan.get("scope")=="galar" and
            plan.get("programming_plan_only") is True and plan.get("install_enabled") is False and
            plan.get("release_enabled") is False and plan.get("save_files_touched") is False and
            hex64(plan.get("plan_sha256")) and plan["plan_sha256"]==digest({k:v for k,v in plan.items() if k!="plan_sha256"}),
            "unverified or altered candidate plan")
    require(isinstance(plan.get("changed"),dict) and plan["changed"] and
            isinstance(plan.get("rollback"),dict) and set(plan["rollback"])==set(plan["changed"]),
            "no exact rollback inventory")
    require(not plan.get("unavailable_digests"),"fetch only missing hash-addressed objects before staging")
    planned=[]
    forbidden=("save","backup","game.exe","game.ini","game.rgss")
    for rel,row in sorted(plan["changed"].items()):
        supported=(rel in SHARED_CATALOGS or re.fullmatch(r"Data/Map7[0-9]{3}\.rxdata",rel) or
                   SCRIPT.fullmatch(rel) or ASSET.fullmatch(rel))
        require(valid_rel(rel) and supported and not any(bad in rel.casefold() for bad in forbidden) and
                isinstance(row,dict) and hex64(row.get("after")) and type(row.get("bytes")) is int and row["bytes"]>0,
                "candidate attempted a forbidden or malformed file")
        before=row.get("before")
        rb=plan["rollback"][rel]
        require(rb=={"restore_sha256":before,"expected_candidate":row["after"]},"rollback preimage changed")
        cached=exact_file(cache,row["after"])
        require(cached.stat().st_size==row["bytes"] and sha_file(cached)==row["after"],
                "cached payload failed exact verification")
        old=None
        if before is not None:
            require(hex64(before),"invalid pinned base preimage")
            old=exact_file(base,rel)
            require(sha_file(old)==before,"observed base no longer matches rollback preimage")
        else:
            dest=base/rel
            require(not dest.exists() and not dest.is_symlink(),"expected-empty base path is occupied")
        planned.append((rel,row,cached,old))
    intermediate=Path(tempfile.mkdtemp(prefix=".galar-stage-",dir=out.parent))
    try:
        for rel,row,new,old in planned:
            target=intermediate/"candidate"/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(new,target)
            require(sha_file(target)==row["after"],"candidate bytes changed during copy")
            if old is not None:
                previous=intermediate/"rollback"/rel
                previous.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(old,previous)
                require(sha_file(previous)==row["before"],"rollback bytes changed during copy")
        receipt={"plan_sha256":plan["plan_sha256"],"files":len(planned),
                 "restore_preimages":sum(old is not None for _,_,_,old in planned),
                 "base_changed":False,"isolated":True,"installed":False,"published":False,"user_saves_touched":False}
        (intermediate/"galar-windows-candidate-proof.json").write_text(
            json.dumps(receipt,sort_keys=True)+"\n",encoding="utf-8")
        require(not out.exists() and not out.is_symlink(),"output became occupied while staging")
        intermediate.rename(out)
        return receipt
    finally:
        if intermediate.exists():
            shutil.rmtree(intermediate)
