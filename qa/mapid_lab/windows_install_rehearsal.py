"""Hosted-only first-install rehearsal for the native Windows MapID Lab."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import stat
import subprocess
import sys

DONOR="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
ENGINE="5c75e92fcbb6ec50b9f8fc61913d751a8945d6a1fc69c3017c7b8686b532bf04"
SCRIPTS="45a274306e513d760670d6b01803d9b12d797ce97efb388bbde6f73c18a52bda"
OWNER=b"blue-mapid-lab-launcher-v1\n"
NAME="Blue-MapID-Lab"
REPO="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
BRANCH="refs/heads/feature/mapid-blocos-regionais"
META={"Blue-MapID-Lab.exe",".blue-mapid-lab-owner","native-title-stage.json"}
RENDERERS={"opengl32.dll","libglapi.dll","libgallium_wgl.dll"}
MARKER="MAPID_W09A_WINDOWS_INSTALL_AND_NATIVE_HIGH_CONTINUE_OK"
HIGH="MAPID_W07B2D_WINDOWS_NATIVE_HIGH_COLD_CONTINUE_OK"


def require(condition,label):
    if not condition:
        raise ValueError(label)


def exists(path):
    return os.path.lexists(path)


def plain(path, directory):
    props=path.lstat()
    require(not props.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
            if hasattr(props,"st_file_attributes") else not path.is_symlink(),"reparse_point_refused")
    require(stat.S_ISDIR(props.st_mode) if directory else stat.S_ISREG(props.st_mode),"unexpected_path_type")
    if not directory:
        require(props.st_nlink==1,"multiply_linked_source_refused")
    return props


def name(value):
    require(isinstance(value,str) and value and "\\" not in value and ":" not in value,"invalid_filename")
    parts=value.split("/")
    require(all(p not in ("",".","..") and not p.endswith((" ","."))
                and not re.search(r'[<>:"|?*\x00-\x1f]',p)
                and not re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?",p,re.I)
                for p in parts),"unsafe_windows_filename")
    return PurePosixPath(*parts)


def digest(path):
    plain(path,False)
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def identity(rows):
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(",",":"),
                                     ensure_ascii=False).encode()).hexdigest()


def actual(root, exclude_git=False):
    plain(root,True)
    files={}
    spell={}
    def walk(where, prefix=""):
        for item in where.iterdir():
            part=prefix+item.name
            if exclude_git and part=="runtime/.git":
                plain(item,True)
                continue
            logical=name(part).as_posix()
            folded=logical.casefold()
            require(folded not in spell,"casefold_filename_collision")
            spell[folded]=logical
            props=item.lstat()
            isdir=stat.S_ISDIR(props.st_mode)
            plain(item,isdir)
            if isdir:
                walk(item,logical+"/")
            else:
                files[logical]=item
    walk(root)
    return files


def git(runtime,*args):
    p=subprocess.run(["git","-C",str(runtime),*args],capture_output=True,timeout=80)
    require(p.returncode==0,"donor_git_inventory_failed")
    return p.stdout.decode("utf-8","strict")


def make_manifest(src):
    runtime=src/"runtime"
    require(git(runtime,"rev-parse","HEAD").strip()==DONOR,"wrong_public_donor_revision")
    rows=git(runtime,"ls-files","--stage","-z").split("\0")[:-1]
    owners={}
    folded=set()
    for row in rows:
        header,logical=row.split("\t",1)
        require(re.fullmatch(r"100(?:644|755) [0-9a-f]{40} 0",header),"donor_git_index_not_regular_stage_zero")
        logical=name("runtime/"+logical).as_posix()
        require(logical.casefold() not in folded,"donor_git_case_collision")
        folded.add(logical.casefold())
        owners[logical]="pinned_public_donor"
    require(len(owners)==31_188,"unexpected_donor_inventory_size")
    stage=json.loads((src/"native-title-stage.json").read_bytes())
    render=stage.get("renderer",{})
    require(set(render)<=RENDERERS and "opengl32.dll" in render,"unexpected_renderer_manifest")
    expected_replacements={"mkxp.json"}|set(render)
    tracked_log=git(runtime,"diff","--name-only","-z","HEAD").split("\0")[:-1]
    require(set(tracked_log)<=expected_replacements and "mkxp.json" in tracked_log,
            "unexpected_worktree_change_from_donor")
    owners["runtime/mkxp.json"]="lab_identity"
    owners.update({"runtime/"+p:"pinned_renderer" for p in render})
    owners.update({p:"lab_package" for p in META})
    physical=actual(src,exclude_git=True)
    require(set(physical)==set(owners),"unexpected_or_missing_payload_filename")
    require((src/".blue-mapid-lab-owner").read_bytes()==OWNER,"candidate_lab_owner_invalid")
    require(digest(runtime/"Game.exe")==ENGINE and digest(runtime/"Data/Scripts.rxdata")==SCRIPTS,
            "public_donor_runtime_or_scripts_changed")
    require(digest(runtime/"mkxp.json")==stage["configuration"],"lab_config_digest_mismatch")
    require(all(digest(runtime/p)==d for p,d in render.items()),"renderer_digest_mismatch")
    manifest={p:{"owner":own,"sha256":digest(physical[p]),"bytes":physical[p].stat().st_size}
              for p,own in sorted(owners.items())}
    return manifest


def copy_one(source, target, row):
    plain(source,False)
    target.parent.mkdir(parents=True,exist_ok=True)
    plain(target.parent,True)
    sha=hashlib.sha256()
    total=0
    with source.open("rb") as inp,target.open("xb") as out:
        while data:=inp.read(1024*1024):
            sha.update(data)
            total+=len(data)
            out.write(data)
        out.flush()
    require((sha.hexdigest(),total)==(row["sha256"],row["bytes"]),"source_changed_during_copy")
    require(digest(target)==row["sha256"],"staged_copy_hash_mismatch")


def publish(payload,dest,manifest):
    plain(dest.parent,True)
    require(not exists(dest),"install_destination_already_exists")
    require(set(actual(payload))==set(manifest),"staged_payload_inventory_changes")
    # Windows MoveFileEx via os.rename (not replace) also refuses a new occupant.
    payload.rename(dest)
    require(set(actual(dest))==set(manifest),"installed_inventory_changes")


def setup_candidate(src,mesa):
    from crash_recovery import file_bytes, no_link
    from native_modular_title import verify_modular_package
    from stage_windows_native_launcher import intro_preflight
    from stage_windows_native_title import ALIAS, ART_SHA256, ORG, stock_title_config
    runtime=src/"runtime"
    plain(src,True)
    plain(mesa,True)
    require(git(runtime,"rev-parse","HEAD").strip()==DONOR,"wrong_public_donor_revision")
    require(digest(runtime/"Game.exe")==ENGINE and digest(runtime/"Data/Scripts.rxdata")==SCRIPTS
            and digest(runtime/"Graphics/Titles/title.png")==ART_SHA256
            and not exists(runtime/"BlueMapIDObserver.rb"),"original_donor_boot_pins_failed")
    intro=intro_preflight(runtime)
    active=verify_modular_package(runtime)
    conf=runtime/"mkxp.json"
    conf.write_text(stock_title_config(file_bytes(conf).decode("utf-8-sig")),encoding="utf-8",newline="\n")
    renderer={}
    for lib in sorted(RENDERERS):
        p=mesa/"x64"/lib
        if p.is_file() and no_link(p):
            data=file_bytes(p)
            (runtime/lib).write_bytes(data)
            renderer[lib]=hashlib.sha256(data).hexdigest()
    require("opengl32.dll" in renderer,"renderer_not_staged")
    report={"runtime":ENGINE,"configuration":digest(conf),"original_scripts":SCRIPTS,"title_png":ART_SHA256,
            "intro_assets":intro,"active_modular_title":active,"org":ORG,"app":ALIAS,"renderer":renderer}
    exclusive_json(src/"native-title-stage.json",report)


def exclusive_json(p,obj):
    with p.open("x",encoding="utf-8") as out:
        json.dump(obj,out,indent=2,ensure_ascii=False)
        out.write("\n")


def paths():
    require(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true"
            and os.getenv("RUNNER_OS")=="Windows" and os.getenv("GITHUB_REPOSITORY")==REPO
            and os.getenv("GITHUB_REF")==BRANCH,"disposable_hosted_windows_branch_required")
    root=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    plain(root,True)
    return root,root/"w09-source"/NAME,root/"w07b2a-install",root/"blue-mapid-mesa"


def install():
    root,src,base,_=paths()
    plain(src.parent,True)
    require(not exists(base),"exclusive_destination_parent_exists")
    manifest=make_manifest(src)
    stamp=identity(manifest)
    base.mkdir()
    dest=base/NAME
    reject=base/"foreign"
    reject.mkdir()
    sent=reject/"untouched.bin"
    sent.write_bytes(b"outside the installation")
    blocker=base/"unused_stage"
    blocker.mkdir()
    try:
        publish(blocker,reject,manifest)
    except ValueError as e:
        require(str(e)=="install_destination_already_exists","unexpected_existing_destination_result")
    else:
        raise ValueError("unsafe_existing_destination_was_accepted")
    require(sent.read_bytes()==b"outside the installation","foreign_destination_changed")
    blocker.rmdir()
    junction=base/"blocked-link"
    proc=subprocess.run(["cmd","/d","/c","mklink","/J",str(junction),str(reject)],
                        capture_output=True,timeout=10)
    require(proc.returncode==0,"could_not_create_owned_junction_control")
    try:
        try:
            plain(junction,True)
        except ValueError as e:
            require(str(e)=="reparse_point_refused","unexpected_junction_control_result")
        else:
            raise ValueError("unsafe_junction_was_accepted")
    finally:
        junction.rmdir()
    require(sent.read_bytes()==b"outside the installation","junction_neighbor_changed")
    tx=base/(".stage-"+secrets.token_hex(12))
    tx.mkdir()
    content=tx/"payload"
    content.mkdir()
    first=".blue-mapid-lab-owner"
    lease={"manifest_sha256":stamp,"path":first,"row":manifest[first]}
    exclusive_json(tx/"lease.json",lease)
    result=subprocess.run([sys.executable,__file__,"interrupt",tx.name],capture_output=True,timeout=12)
    require(result.returncode==86 and json.loads((tx/"lease.json").read_bytes())==lease
            and set(actual(tx))=={"lease.json","payload/"+first}
            and digest(content/first)==lease["row"]["sha256"] and not exists(dest),
            "owned_interrupted_stage_not_verified")
    # Exact confirmed child and inventory only. Do not remove arbitrary folders.
    (content/first).unlink()
    content.rmdir()
    (tx/"lease.json").unlink()
    tx.rmdir()
    require(not exists(tx) and not exists(dest) and identity(make_manifest(src))==stamp,
            "safe_same_digest_retry_not_established")
    started=base/(".retry-"+secrets.token_hex(12))
    started.mkdir()
    for p,row in manifest.items():
        copy_one(src/p,started/p,row)
    publish(started,dest,manifest)
    require(digest(dest/"runtime/Game.exe")==ENGINE and digest(dest/"runtime/Data/Scripts.rxdata")==SCRIPTS
            and not exists(dest/"runtime/.git") and sent.read_bytes()==b"outside the installation",
            "installed_boundary_or_neighbor_changed")
    exclusive_json(root/"mapid-w09a-install-local.json",{"status":"installed_for_native_qa",
        "revision":os.environ["GITHUB_SHA"],"donor":DONOR,"manifest_sha256":stamp,
        "file_count":len(manifest),"ownership_counts":{o:sum(row["owner"]==o for row in manifest.values())
          for o in sorted(set(r["owner"] for r in manifest.values()))},
        "no_checkout_metadata_installed":True,"initial_install_absent":True,
        "preexisting_destination_refused":True,"junction_refused":True,
        "neighbor_unchanged":True,"controlled_interruption_after_first_owned_file":True,
        "interrupted_stage_removed":True,"same_manifest_retry_successful":True,
        "engine":ENGINE,"scripts":SCRIPTS,"launcher_sha256":digest(dest/(NAME+".exe"))})
    print("W09A hosted first install complete; native witness pending")


def interrupted(tx_name):
    _,src,base,_=paths()
    require(re.fullmatch(r"\.stage-[0-9a-f]{24}",tx_name) is not None,"invalid_owned_stage_token")
    tx=base/tx_name
    for d in (base,tx,tx/"payload"):
        plain(d,True)
    lease=json.loads((tx/"lease.json").read_bytes())
    require(set(actual(tx))=={"lease.json"} and lease["path"]==".blue-mapid-lab-owner"
            and lease["row"]["owner"]=="lab_package","wrong_interruption_checkpoint")
    copy_one(src/lease["path"],tx/"payload"/lease["path"],lease["row"])
    os._exit(86)


def verify():
    root,_,base,_=paths()
    report=json.loads((root/"mapid-w09a-install-local.json").read_bytes())
    native=json.loads((root/"mapid-w07b2d-high-continue.json").read_bytes())
    cp=native["checkpoint"]
    require(report["revision"]==native["revision"]==os.environ["GITHUB_SHA"]
            and report["donor"]==native["donor"]==DONOR
            and report["launcher_sha256"]==native["launcher_sha256"]
            and report["engine"]==native["native_engine_sha256"]==ENGINE
            and report["scripts"]==native["unchanged_native_scripts"]==SCRIPTS
            and native["marker"]==HIGH and cp["map"]==1000 and cp["xy"]==[12,16]
            and cp["negative_images"]==["original low 32","serialized high A"]
            and cp["mandatory_disk_only_regions"]==["left_disk_only","right_disk_only"]
            and native["slot_unchanged_after_cold_continue"] is True
            and native["fixture"]["repository_origin"]=="pinned_preinstall_checkout"
            and not exists(base/NAME/"runtime/.git")
            and native["application_identity"]=={"org":NAME,"app":"QA-Native-Title"},
            "installed_native_high_continue_receipt_mismatch")
    require((base/"foreign"/"untouched.bin").read_bytes()==b"outside the installation",
            "native_run_touched_foreign_neighbor")
    report.update({"status":MARKER,"native_runtime_receipt":HIGH,"native_checkpoint":{"map":1000,"xy":[12,16],
        "source":"two non-alias disk-only regions","negative_controls":cp["negative_images"]},
        "synthetic_slot_preserved":True,"fixture_repository":"pinned_preinstall_checkout",
        "installed_runtime_git_metadata_absent_after_native_launch":True,"scope":"hosted Windows installation rehearsal; no customer machine or publication"})
    exclusive_json(root/"mapid-w09a-windows-install.json",report)
    print(MARKER)


if __name__=="__main__":
    command=sys.argv[1:]
    if command==["prepare"]:
        _,src,_,mesa=paths()
        setup_candidate(src,mesa)
    elif command==["install"]:
        install()
    elif command==["verify"]:
        verify()
    elif len(command)==2 and command[0]=="interrupt":
        interrupted(command[1])
    else:
        raise SystemExit("expected known hosted install rehearsal command")
