"""Assemble a Windows-only Kanto POCO parity candidate on top of installed Paldea."""
from hashlib import sha1,sha256
import json
import re
import struct
import subprocess
from pathlib import Path
import zlib

from server.ruby_marshal import integer, loads, text
from scripts.mapid_windows.poco_kanto_west_stage import plan

ROOT=Path(__file__).resolve().parents[2]
TOOLS=Path(__file__).resolve().parent
REF="dd189222d8495457a0a7b667a89eac5fcce8792e:android/poco-kanto-20261215-v6/"
CURRENT="39354f1c9b4660d443372f3a52bd669888752af2"


def need(ok,why):
    if not ok:
        raise ValueError(why)


def sha(raw):
    return sha256(raw).hexdigest()


def git(path):
    return subprocess.check_output(["git","-C",str(ROOT),"show",path])


def ruby(value):
    if isinstance(value,str):
        return json.dumps(value,ensure_ascii=False).replace("#{","\\#{")
    if type(value) is int:
        return str(value)
    if isinstance(value,list):
        return "["+",".join(map(ruby,value))+"]"
    if isinstance(value,dict):
        return "{"+",".join(ruby(k)+"=>"+ruby(v) for k,v in value.items())+"}"
    raise ValueError("Unsupported POCO role catalog value")


def replace_comp(raw,source,transform):
    current=loads(raw)
    if source==b"Main":
        matches=[row for row in current if row[1]==source]
    else:
        plugin=[row for row in current if row[0]==b"Blue Battle Presentation and Story"]
        need(len(plugin)==1,"Windows story plugin missing")
        matches=[row for row in plugin[0][2] if row[0]==source]
    need(len(matches)==1,"Ambiguous compiled source")
    row=matches[0]
    before=row[-1]
    old=zlib.decompress(before).decode("utf-8-sig")
    after=zlib.compress(transform(old).encode("utf-8"))
    token=lambda data:b'"'+integer(len(data))+data
    needle=token(before)
    need(raw.count(needle)==1,"Ambiguous compressed source token")
    changed=raw.replace(needle,token(after),1)
    row[-1]=after
    need(loads(changed)==current,"Changes escaped the intended compiled source")
    return changed


def source_patch(old,append):
    need("BLUE_WINDOWS_POCO_KANTO_CATALOG" not in old,"Kanto rules are already bound")
    return old+"\n"+append


def main_patch(text_body):
    hook="    BlueWindowsPaldeaPrologue.install_visuals!"
    need(text_body.count(hook)==1,"Unexpected Windows engine init point")
    return text_body.replace(hook,hook+"\n    BlueWindowsPocoKanto.install!",1)


def build(base,fixture,phone_tiles):
    base,fixture,phone_tiles=(Path(x).resolve(strict=True) for x in (base,fixture,phone_tiles))
    need(base.parent.name==CURRENT and base.name=="runtime" and
         fixture.name=="isolated" and fixture.parent.name=="MapID-Windows-POCO-Parity-20261215",
         "Unexpected Windows candidate structure")
    pins=json.loads(git(REF+"manifest.json"))["after"]
    def overlay(rel):
        body=git(REF+"overlay/"+rel)
        need(sha(body)==pins[rel],f"Donor changed {rel}")
        return body
    windows=loads((base/"Data/Tilesets.rxdata").read_bytes())
    phone=loads(phone_tiles.read_bytes())
    def proof(mid,body):
        j=body.attrs["@tileset_id"]
        a,b=windows[j].attrs,phone[j].attrs
        cells=body.attrs["@data"].data
        ids=set(struct.unpack_from(f"<{(len(cells)-20)//2}H",cells,20))-{0}
        for k in ("@tileset_name","@autotile_names"):
            need(a[k]==b[k],f"Wrong atlas binding {mid}:{k}")
        for k in ("@passages","@priorities","@terrain_tags"):
            for t in ids:
                pos=20+2*t
                need(a[k].data[pos:pos+2]==b[k].data[pos:pos+2] and len(a[k].data[pos:pos+2])==2,
                     f"Wrong tile rules {mid}:{t}")
        need((base/"Graphics/Tilesets"/(text(a["@tileset_name"])+".png")).is_file(),
             "Windows atlas missing")
        return True
    catalog={row["number"]:row for row in json.loads(git("HEAD:data/kanto-music.json"))["files"]}
    def sound(n):
        row=catalog[n]
        if n in (38,39):
            return overlay(row["game_path"])
        path=base/row["game_path"]
        value=path.read_bytes() if path.is_file() else git("HEAD:"+row["repo_path"])
        raw=b"blob "+str(len(value)).encode()+b"\0"+value
        need(sha1(raw).hexdigest()==row["git_blob_sha"],f"Unverified music asset {n}")
        return value
    files,_pbs=plan(base,overlay,proof,sound)
    for rel in sorted(k for k in pins if k.startswith("Graphics/")):
        need(re.fullmatch(r"Graphics/(?:Characters|Trainers)/Blue[_A-Za-z0-9 .]+[.]png",rel,re.I),
             f"Unexpected Kanto graphic {rel}")
        raw=overlay(rel)
        if (base/rel).is_file():
            need((base/rel).read_bytes()==raw,f"Shared graphic conflict {rel}")
        else:
            files[rel]=raw

    rows=json.loads((TOOLS/"poco_kanto_west_catalog.json").read_bytes())
    need(rows["origin_roles_sha256"]==pins["Data/blue-kanto-west-south/Roles.rb"],
         "Donor role digest changed")
    payload="BLUE_WINDOWS_POCO_KANTO_CATALOG = "+ruby([rows[k] for k in ("types","teams","encounters")])+".freeze\n"
    payload+="\n".join((TOOLS/x).read_text(encoding="utf-8") for x in
                       ("poco_kanto_west_events.rb","poco_kanto_west_install.rb"))
    data="Data/PluginScripts.rxdata"
    files[data]=replace_comp((base/data).read_bytes(),b"RegionStart.rb",lambda s:source_patch(s,payload))
    region="Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb"
    files[region]=source_patch((base/region).read_text(encoding="utf-8-sig"),payload).encode("utf-8")
    data="Data/Scripts.rxdata"
    files[data]=replace_comp((base/data).read_bytes(),b"Main",main_patch)
    files["Data/blue-windows-poco-kanto.txt"]=b"BLUE_WINDOWS_POCO_KANTO_V6\n"
    cfg=json.loads((base/"mkxp.json").read_bytes())
    cfg.update(dataPathOrg="Blue MapID Disposable QA",dataPathApp="POCO Parity 20261215",
               windowTitle="Blue MapID - Kanto candidato")
    files["mkxp.json"]=(json.dumps(cfg,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
    for rel,value in files.items():
        path=(fixture/rel).resolve()
        need(path.is_relative_to(fixture),f"Path escaped clone: {rel}")
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(value)
    return {rel:sha(value) for rel,value in files.items()}
