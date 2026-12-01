"""Read-only opening compatibility on the exact disposable Windows mixed tree."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/"scripts/regions")]

from kalos_opening_bundle import opening_layouts,native_map,ports_for
from server.ruby_marshal import loads,text

STRUCTURAL_SHA="ea6d59c74ed3ba067165aa379ed33b3cf6f722756c5509c91c7d26d3e56dccb7"
CENSUS_SHA="89d43c6770ab25e4ec96631fdf07ec94d80eefab29e828b0e72233a0c39cf481"
INDEX_SHA="4a1de157287d8cb1b815a3b369f54a238909abf5a3bdad8fd6c53b5c58ea3aac"
ROLES={
 "5":("Outside","269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650",
      "fba350b07b115503e7a5854d01a91e465d8a64bea88e2a5a8863ca63db1da12c",
      "a4bccaa361437546042ada2f95e4ada614c50c60f024f558b5155dd3ba1727e9",
      "573b6c86b6e50f949799793fe35ce164d375be4758b53b42e508fa3e15c5f693",
      ("Sea","Sea without shore","Sea deep","Sand shore","Flowers1","Water rock","Fountain1")),
 "7":("Interior general","4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440",
      "0295d5c3d2f4600dd39084eff57eb3a2bc260e901a254479437a171486d3f1bd",
      "9240ffca69591dbe3602d230def12a320fdf28bf1bf93734fa84b1ebf69961c9",
      "67759cb8981c23069c02112aad1c3dbc5c241fdfa0ab6b1358bd279f96311aa2",
      ("Fountain2","","","","","","")),
}
AUTOS={
 "Flowers1":"340e8900d0e5f55f75f8700847b24cb04e6326ae9d404a52f54301def1eae865",
 "Fountain1":"37a5b684fe59ba1ddda36ebbcf477f9bd67de98622cb5c3754eb27f0370c62e1",
 "Fountain2":"7109ecabbf6b4d96dc212a9a06f3261da24d034ab3e396ed5d6f4369bc2d0823",
 "Sand shore":"82476338479497538079dce1f37d0cbdd6f6d1f4e20d5753ffec0ef1368691db",
 "Sea deep":"a30338d8db57ec3381a8655a6f2544ed7006db4f151f9dcc59c4db66ced8f9c7",
 "Sea without shore":"1372e0609a2377b1248d0774a77ff61d938d2667e885384aadc9e52ac0899645",
 "Sea":"abedadfe35d9d8bea6b3f46a076297c9b42ebd5a68fcc28703b13397d3478da0",
 "Water rock":"678b8c1aef393ecb9b7a9b6b5656fd188a2af75643f066b7002e7473088f75dc",
}
PREFIXES=("FRLG_Preview_","FRLG_Pilot_","")
MAP=re.compile(r"Map(\d+)\.rxdata",re.I)


def need(value,message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return sha256(raw).hexdigest()


def aggregate(rows):
    return sha(json.dumps(sorted(rows.items()),ensure_ascii=True,separators=(",",":")).encode("ascii"))


def strict(raw):
    def unique(pairs):
        values={}
        for k,v in pairs:
            need(k not in values,"Duplicate JSON key")
            values[k]=v
        return values
    result=json.loads(raw.decode("utf-8-sig"),object_pairs_hook=unique)
    need(type(result) is dict,"Expected evidence object")
    return result


def checked(root,rel):
    p=root
    for piece in Path(rel).parts:
        need(piece not in (".","..") and not Path(piece).is_absolute(),"Unsafe path")
        p=p/piece
        info=p.lstat()
        need(not p.is_symlink() and not (getattr(info,"st_file_attributes",0)&0x400),
             "Unsafe symlink or reparse point")
    return p


def read(root,rel,limit=24*1024*1024):
    p=checked(root,rel)
    info=p.stat()
    need(stat.S_ISREG(info.st_mode) and 0<info.st_size<=limit,"Unexpected file kind/size: "+str(rel))
    return p.read_bytes()


def native_role(game,role,mid,native):
    name,graphic,passages,tags,priorities,autotiles=ROLES[role]
    donor=loads(read(game,f"Data/Map{mid:03d}.rxdata"))
    need(donor.name=="RPG::Map","Installed donor is not an RMXP map")
    a=donor.attrs
    index=a["@tileset_id"]
    need(type(index) is int and 0<index<len(native),"Invalid installed tileset ID")
    definition=native[index]
    need(definition.name=="RPG::Tileset","Unexpected donor tileset class")
    slot=definition.attrs
    actual=text(slot["@tileset_name"])
    need(actual in {prefix+name for prefix in PREFIXES},"Role got a different shared palette")
    binary=read(game,f"Graphics/Tilesets/{actual}.png")
    need(sha(binary)==graphic and binary[:16]==b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR",
         "Shared role PNG changed: "+name)
    w,h=struct.unpack_from(">II",binary,16)
    need(w==256 and h>0 and h%32==0,"Invalid native palette dimensions")
    for field,field_sha in (("@passages",passages),("@terrain_tags",tags),("@priorities",priorities)):
        need(sha(slot[field].data)==field_sha,"Changed native "+field+" in "+name)
    names=[text(a) for a in slot["@autotile_names"]]
    need(len(names)==len(autotiles),"Shared autotile groups changed")
    found=0
    for received,expected in zip(names,autotiles,strict=True):
        if not expected:
            need(received=="","Unexpected autotile slot")
            continue
        need(received in {prefix+expected for prefix in PREFIXES},"Autotile slot identity changed")
        need(sha(read(game,f"Graphics/Autotiles/{received}.png"))==AUTOS[expected],"Shared autotile bytes changed")
        found+=1
    known={t for (t,) in struct.iter_unpack("<H",a["@data"].data[20:])}
    return (index,slot["@passages"].data,384+8*(h//32),known,graphic,slot["@terrain_tags"]),found


def geometry(game,roles):
    """Audit all eleven anonymous shapes without serializing or writing any."""
    native=loads(read(game,"Data/Tilesets.rxdata"))
    need(isinstance(native,list),"Invalid native tilesets")
    selected={}
    aux_count=0
    for role in ROLES:
        selected[role],count=native_role(game,role,roles[role],native)
        aux_count+=count
    layout=opening_layouts()
    logical=[]
    edges=set()
    for key,spec in layout.items():
        role=spec["kanto_map_role"]
        m,land=native_map(spec,selected[role])
        for row in ports_for(key,layout,land):
            edges.add((key,row["target"]))
        need(not m.attrs["@events"],"Unexpected active event in anonymous geometry")
        logical.append({"key":key,"bounds":[m.attrs["@width"],m.attrs["@height"]],"role":role})
    need(len(logical)==11 and len(edges)==20 and all((b,a) in edges for a,b in edges) and aux_count==8,
         "Opening symbols, graph or graphic count changed")
    marker=None
    for name in ("Object sign","sign","Object ball"):
        try:
            png=read(game,f"Graphics/Characters/{name}.png")
        except FileNotFoundError:
            continue
        need(png[:16]==b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR","Bad installed QA marker")
        marker={"name":name,"sha256":sha(png),"note":"installed visual only; no runtime or publication proof"}
        break
    need(marker is not None,"No preexisting named event graphic")
    return {"logical_maps":sorted(logical,key=lambda a:a["key"]),"symbolic_ports":len(edges),
            "tileset_pngs":2,"autotile_pngs":aux_count,"installed_marker":marker}


def audit(game,census_raw,structural_raw):
    need(sha(census_raw)==CENSUS_SHA and sha(structural_raw)==STRUCTURAL_SHA,"Exact prior evidence required")
    census,mixed=strict(census_raw),strict(structural_raw)
    need(mixed["status"]=="WINDOWS_SHARED_MIXED_STRUCTURAL_TRIAL_NOT_INSTALLABLE" and mixed["allocations"]==[]
         and mixed["index_after_sha256"]==INDEX_SHA and mixed["result_map_count"]==677,
         "Not the pinned detached mixed candidate")
    original=read(game,"Data/MapInfos.rxdata")
    need(sha(original)==INDEX_SHA,"Mixed candidate MapInfos changed")
    infos=loads(original)
    base=set(census["indexed"])
    need(len(base)==600 and type(infos) is dict and len(infos)==677 and base<=infos.keys() and
         all(type(i) is int and 1<=i<=999 and row.name=="RPG::MapInfo" for i,row in infos.items()),
         "Mixed map registry has wrong inventory")
    hashes={}
    for p in checked(game,"Data").iterdir():
        match=MAP.fullmatch(p.name)
        if not match:
            continue
        mid=int(match[1])
        need(p.name==f"Map{mid:03d}.rxdata" and mid not in hashes and mid in infos,"Noncanonical or orphan map")
        hashes[mid]=sha(read(game,f"Data/{p.name}"))
    need(hashes.keys()==infos.keys(),"Mixed physical map set differs from index")
    separate=lambda members:aggregate({mid:hashes[mid] for mid in members})
    need(separate(base)==mixed["snapshot_preserved_sha256"] and
         separate(hashes.keys()-base)==mixed["johto_candidate_payload_sha256"],
         "Mixed physical map hashes changed")
    receipt_raw=read(game,"Data/blue-kanto-install.json")
    r=strict(receipt_raw)
    kanto=r["maps"]
    need(type(kanto) is dict and all(type(i) is int and 1<=i<=999 for i in kanto.values()),
         "Invalid role ID in Kanto receipt")
    ids=set(kanto.values())
    need(r.get("source")=="Essentials FRLG 21.1" and r.get("schema")==1 and
         len(kanto)==len(ids)==182 and ids==set(census["kanto_owned_ids"]) and
         separate(ids)==mixed["kanto_preserved_sha256"] and
         all(r["installed_sha256"].get(f"Data/Map{i:03d}.rxdata")==hashes[i] for i in ids),
         "Installed Kanto roles/receipt cannot be trusted")
    result=geometry(game,kanto)
    need(read(game,"Data/MapInfos.rxdata")==original and read(game,"Data/blue-kanto-install.json")==receipt_raw,
         "Published evidence changed during read")
    return {"status":"KALOS_OPENING_MIXED_DONOR_COMPATIBILITY_ONLY","mixed_maps":len(infos),
            "mapinfos_sha256":INDEX_SHA,"structural_run":46575080308,"structural_artifact":15452362997,
            "game_booted":False,"can_install":False,"ready":False,"allocations":[]}|result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game",type=Path,required=True)
    p.add_argument("--census",type=Path,required=True)
    p.add_argument("--structural-proof",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
             os.getenv("RUNNER_ENVIRONMENT")=="github-hosted","Only on the disposable hosted Windows candidate")
        scratch=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
        game=a.game.absolute()
        need(game.name=="mixed-native-game" and game.is_relative_to(scratch) and
             checked(scratch,game.relative_to(scratch))==game,"Expected exact throwaway mixed clone")
        raw=[read(scratch,path.absolute().relative_to(scratch),128*1024) for path in (a.census,a.structural_proof)]
        print(json.dumps(audit(game,*raw),sort_keys=True),flush=True)
    except (OSError,ValueError,KeyError,TypeError,IndexError,AttributeError) as err:
        p.exit(2,f"Read-only mixed donor check blocked: {err}\n")


if __name__=="__main__":
    main()
