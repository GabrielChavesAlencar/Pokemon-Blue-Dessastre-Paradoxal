"""Apply or reverse reviewed source deltas in the disposable witness only."""
import json
import os
from pathlib import Path
import sys
import tempfile
import subprocess
import zlib

from scripts.mapid_windows.celadon_windows import loads, check, sha

HERE=Path(__file__).resolve().parent
SERIES=("west","asado","legends","zero","zero_paths")


def profile(root):
    if not (root/"Data/Map8018.rxdata").is_file():
        return ()
    if (root/"Data/MapIDZero.rb").is_file():
        final=manifest("zero_paths")["files"]["Data/Map8051.rxdata"]["after"]
        return SERIES[:5] if digest(root/"Data/Map8051.rxdata")==final else SERIES[:4]
    if (root/"Data/MapIDLegends.rb").is_file():
        return SERIES[:3]
    return SERIES[:2] if (root/"Data/MapIDAsado.rb").is_file() else SERIES[:1]


def manifest(name):
    check(name in SERIES, "Unknown campaign stage")
    return json.loads((HERE/(name+".json")).read_bytes())


def digest(path):
    return sha(path.read_bytes()) if path.is_file() else None


def verify_history(root, stages):
    latest={}
    for name in stages:
        for key, row in manifest(name)["files"].items():
            if key in latest:
                check(latest[key]==row["before"], "Broken preimage chain "+key)
            latest[key]=row["after"]
    for key,value in latest.items():
        check(digest(root/key)==value, "Overlay hash mismatch "+key)
    return latest


def store(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    pending=path.with_name(path.name+".mapid-stage")
    with pending.open("xb") as stream:
        stream.write(data)
    os.replace(pending,path)


def verify_ruby(work,root,files,stage):
    check(digest(work/"runtime/x64-msvcrt-ruby310.dll")==digest(root/"x64-msvcrt-ruby310.dll")!=None,"Ruby DLL")
    scripts={k:v for k,v in files.items() if k.endswith(".rb")}
    if "Data/Scripts.rxdata" in files:
        scripts["Main"]=next(zlib.decompress(v) for _,key,v in loads(files["Data/Scripts.rxdata"]) if key==b"Main")
    with tempfile.TemporaryDirectory(dir=work) as base:
        program=[]
        for num,(name,raw) in enumerate(scripts.items()):
            path=Path(base)/f"script{num}.rb"
            path.write_bytes(raw)
            program.append(f'RubyVM::InstructionSequence.compile(File.binread({json.dumps(path.as_posix())}).force_encoding("UTF-8"))')
        program.append(f'puts "COMPILED {len(scripts)}"')
        fixture=HERE/("test_"+stage+".rb")
        if fixture.is_file():
            code=fixture.read_text(encoding="utf8")
            for name,raw in scripts.items():
                code=code.replace("# INSERT "+name+"\n",raw.decode()+"\n")
            check("# INSERT " not in code, "Unresolved test dependency")
            program.append(code)
        path=Path(base)/"run.rb"
        path.write_bytes("\n".join(program).encode())
        r=subprocess.run([sys.executable,"-B",str(work/"ruby.py"),str(path)],
                         capture_output=True,encoding="utf8",errors="replace")
    check(r.returncode==0 and "COMPILED " in r.stdout,r.stdout[-450:]+r.stderr[:900])
    print(r.stdout)
    return r.stdout


def restore(root,backup,manifest,keys):
    for key in keys:
        row=manifest[key]
        check(digest(root/key)==row["after"] and digest(backup/key)==row["before"],"Rollback conflict "+key)
    for key in reversed(keys):
        if manifest[key]["before"] is None:
            (root/key).unlink()
        else:
            store(root/key,(backup/key).read_bytes())
    check(all(digest(root/k)==manifest[k]["before"] for k in keys),"Rollback incomplete")


def apply(work,stage,mode):
    from scripts.mapid_windows.audit_regional_candidate import audit
    from importlib import import_module
    plan=manifest(stage)
    entries=plan["files"]
    home=work/"dot-windows-campaign-witness-20261215"
    root=home/"candidate"
    backup=home/("prior-"+stage+"-20261216"+("-r2" if stage=="legends" else ""))
    check(root.resolve()==root and backup.resolve()==backup and root.is_dir(),"Wrong candidate")
    for key in entries:
        check(key.startswith(("Data/","Plugins/","Graphics/")) and ".." not in key and
              key.endswith((".png",".rb",".rxdata",".json",".dat")) and
              (root/key).resolve()==root/key and (backup/key).resolve()==backup/key,"Unexpected path")
    if mode=="rollback":
        check(json.loads((backup/"plan.json").read_bytes())==plan,"Unrecognized backup")
        restore(root,backup,entries,list(entries))
        print(audit(root))
        return
    if mode=="check":
        verify_history(root,SERIES[:SERIES.index(stage)+1])
        verify_ruby(work,root,{k:(root/k).read_bytes() for k in entries},stage)
        print(audit(root))
        return
    check(mode in ("rehearse","install"),"Unsupported mode")
    builder=import_module("scripts.mapid_windows.campaign."+stage)
    files,recreated=builder.build(work)
    check(plan==recreated and set(files)==set(entries),"Delta drift")
    for key,row in entries.items():
        check(digest(root/key)==row["before"] and sha(files[key])==row["after"],"Unexpected input "+key)
    tests=verify_ruby(work,root,files,stage)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        temp=Path(tmp)
        for key,row in entries.items():
            if row["before"]:
                store(temp/"backup"/key,(root/key).read_bytes())
            store(temp/"sandbox"/key,files[key])
        restore(temp/"sandbox",temp/"backup",entries,list(entries))
    print("Rollback OK",len(files))
    if mode=="rehearse":
        return
    before=audit(root)
    backup.mkdir()
    store(backup/"plan.json",json.dumps(plan,indent=2).encode())
    for key,row in entries.items():
        if row["before"]:
            store(backup/key,(root/key).read_bytes())
            check(digest(backup/key)==row["before"],"Bad backup "+key)
    touched=[]
    try:
        for key in sorted(files,key=lambda k:(k=="Data/Scripts.rxdata",entries[k]["before"] is not None)):
            check(digest(root/key)==entries[key]["before"],"Concurrent change "+key)
            store(root/key,files[key])
            touched.append(key)
        verify_history(root,SERIES[:SERIES.index(stage)+1])
        after=audit(root)
        check(after["verified_receipts"]==2,"Seals failed")
        result=dict(before=before,after=after,checks=tests,rollback=True,gameplay=False)
        store(backup/"receipt.json",json.dumps(result,indent=2).encode())
        print(result)
    except BaseException:
        restore(root,backup,entries,touched)
        raise


if __name__=="__main__":
    apply(Path(os.environ["MAPID_WORK"]).resolve(strict=True),*sys.argv[1:])
