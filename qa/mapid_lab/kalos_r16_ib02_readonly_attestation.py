"""Read-only Linux bench check of an owned IB02 seed; no mount or approval.

Input is the absolute parent of blue-mapid-ib02-stage and blue-mapid-ib02.json.
Supply the receipt SHA from an independently authenticated build witness.
Nothing is written, patched, installed, read from saves, or launched.
"""
import argparse
import ast
from copy import deepcopy
from hashlib import sha1, sha256
import json
from pathlib import Path, PurePosixPath
import os
import re
import stat
import struct
import sys
from contextlib import contextmanager

from server.ruby_marshal import RubyData, RubyObject, integer, loads

PROJECT = Path(__file__).resolve().parents[2]
REFERENCE = Path(__file__).with_name("kalos_r16_existing_terrain_provenance.json")
REFERENCE_BLOB = "1e5e4ba37710c7721055f4e0b9687d8c5bf8a66c"
SERIALIZER_BLOB = "c2d77180f3bfaaaaff81e219297a7598aa2ec362"

STAGE = "blue-mapid-ib02-stage"
RECEIPT = "blue-mapid-ib02.json"
MARKER = "MAPID_INTEGRATED_IB02_990_MAPS_ALL_SIX_STRUCTURAL_OK"
MAPS = {"5094":("LOST_HOTEL_NORTE","7"),"5095":("LOST_HOTEL_SUL","7"),
        "5124":("R15","5"),"5125":("R16","5")}
PROTECTED = {5094,5124}
ART = {"5":"QA_Kalos_Win_Outside","7":"QA_Kalos_Win_Interior general"}
LEGACY_SLOTS = {"5":28,"7":29,"36":30}
SHA = re.compile(r"[0-9a-f]{64}\Z")
READY = "Data/blue-kalos-lost-hotel-ready.txt"


def require(condition, why):
    if not condition:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def git_blob(data):
    return sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def load_json(data):
    def unique(rows):
        out = {}
        for k,v in rows:
            require(k not in out, "duplicate JSON field")
            out[k] = v
        return out
    return json.loads(data,object_pairs_hook=unique)


def load_reference():
    raw = REFERENCE.read_bytes()
    require(git_blob(raw) == REFERENCE_BLOB, "reviewed four-map source receipt changed")
    return load_json(raw)


def canonical_serializer():
    raw = (PROJECT/"scripts/regions/stage.py").read_bytes()
    require(git_blob(raw) == SERIALIZER_BLOB, "reviewed Marshal serializer changed")
    selected = [n for n in ast.parse(raw).body if
                (isinstance(n,ast.FunctionDef) and n.name=="serialize") or
                (isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and
                 n.targets[0].id in {"CLASSES","NATIVE"})]
    require(len(selected) == 3, "ambiguous serializer definitions")
    scope = dict(loads=loads, integer=integer, RubyObject=RubyObject, RubyData=RubyData)
    exec(compile(ast.Module(body=selected,type_ignores=[]),"<pinned serializer>","exec"),scope)
    return scope["serialize"]


@contextmanager
def absolute_dir(path):
    require(sys.platform.startswith("linux"), "Linux read-only bench only")
    path=Path(path)
    require(path.is_absolute() and path.anchor=="/" and
            all(p not in {".",".."} for p in path.parts[1:]), "use an absolute owned bench path")
    flags=os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC
    fd=os.open("/",flags)
    try:
        for part in path.parts[1:]:
            nxt=os.open(part,flags,dir_fd=fd)
            os.close(fd)
            fd=nxt
        yield fd
    finally:
        os.close(fd)


@contextmanager
def subdir(parent, name):
    require(name not in {".",".."} and "/" not in name, "bad directory name")
    fd=os.open(name,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


def fingerprint(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)


def raw_at(parent, path, limit):
    parts=PurePosixPath(path).parts
    require(parts and all(n not in {"","/","..","."} for n in parts) and "\\" not in path,
            "invalid relative input")
    fd=os.dup(parent)
    try:
        for part in parts[:-1]:
            with subdir(fd,part) as child:
                nxt=os.dup(child)
            os.close(fd)
            fd=nxt
        child=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=fd)
        with os.fdopen(child,"rb") as stream:
            a=os.fstat(stream.fileno())
            require(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and 0<a.st_size<=limit,
                    "invalid or linked file: "+path)
            data=stream.read(a.st_size+1)
            b=os.fstat(stream.fileno())
            c=os.stat(parts[-1],dir_fd=fd,follow_symlinks=False)
            require(fingerprint(a)==fingerprint(b)==fingerprint(c) and len(data)==a.st_size,
                    "file changed while read: "+path)
            return data
    finally:
        os.close(fd)


def no_marker(stage):
    with subdir(stage,"Data") as data:
        try:
            os.stat(READY.rsplit("/",1)[-1],dir_fd=data,follow_symlinks=False)
        except FileNotFoundError:
            return
    raise ValueError("found a live Hotel readiness marker")


def receipt_at(parent, expected_sha):
    require(isinstance(expected_sha,str) and SHA.fullmatch(expected_sha),
            "provide the SHA-256 of the independently authenticated IB02 receipt")
    raw=raw_at(parent,RECEIPT,2_000_000)
    require(digest(raw)==expected_sha,"IB02 receipt does not match trusted SHA-256")
    d=load_json(raw)
    require(isinstance(d,dict) and d.get("marker")==MARKER and d.get("maps_indexed")==990
            and d.get("stock_unchanged")==207 and d.get("kalos")==165 and
            d.get("kalos_terrain_only") is True and d.get("inter_region_travel_enabled") is False and
            d.get("native_terrain_loads")==0 and d.get("new_transfers")==0, "wrong IB02 seed contract")
    files=d.get("staged_sha256")
    remap=d.get("kalos_palette_slots")
    require(isinstance(files,dict) and len(files)==len({n.casefold() for n in files}) and
            all(isinstance(v,str) and SHA.fullmatch(v) for v in files.values()), "unsealed file paths")
    require(isinstance(remap,dict) and set(remap)=={str(x) for x in LEGACY_SLOTS.values()} and
            all(type(v) is int and v>30 for v in remap.values()) and len(set(remap.values()))==3,
            "unreviewed joined palette identity")
    require(sum(1 for n in files if re.fullmatch(r"Data/Map5[0-9]{3}\.rxdata",n))==165 and
            {f"Data/Map{i}.rxdata" for i in range(5000,5165)} <= files.keys() and READY not in files,
            "receipt does not own the full terrain range or lists readiness")
    return d


def inspect(parent, receipt_sha256, reference, serialize):
    """Internal function with test injection; the CLI always pins the reference."""
    mref=reference["measurements"]["maps"]
    require(set(mref)==set(MAPS),"source roles not fully classified")
    result={"marker":"KALOS_R16_IB02_READ_ONLY_ATTESTATION_OK",
            "receipt_sha256":receipt_sha256,"maps":{},"source_stage_only":True,
            "admitted_for_replacement":False,"files_written":0,"game_launched":False}
    with absolute_dir(parent) as root, subdir(root,STAGE) as stage:
        d=receipt_at(root,receipt_sha256)
        no_marker(stage)
        files=d["staged_sha256"]
        remap=d["kalos_palette_slots"]

        def verified(rel, limit):
            require(rel in files,"missing owner digest: "+rel)
            raw=raw_at(stage,rel,limit)
            require(digest(raw)==files[rel],"raw joined file SHA differs: "+rel)
            return raw

        meta="Data/MapInfos.rxdata"
        defs="Data/Tilesets.rxdata"
        indices=loads(verified(meta,1_200_000))
        palettes=loads(verified(defs,2_500_000))
        require(isinstance(indices,dict) and len(indices)==990 and set(range(5000,5165))<=indices.keys() and
                isinstance(palettes,list),"wrong joined index or palette shape")
        require(all(type(k) is int and k>0 and isinstance(v,RubyObject) and v.name=="RPG::MapInfo"
                    for k,v in indices.items()), "wrong index row class")
        slots={}
        for role, art in ART.items():
            slot=remap[str(LEGACY_SLOTS[role])]
            require(slot<len(palettes),"palette out of range")
            palette=palettes[slot]
            require(isinstance(palette,RubyObject) and palette.name=="RPG::Tileset" and
                    palette.attrs.get("@id")==slot and palette.attrs.get("@tileset_name")==art.encode(),
                    "joined palette owner or graphic alias differs")
            p=deepcopy(palette)
            p.attrs["@id"]=int(role)
            png="Graphics/Tilesets/"+art+".png"
            raw_art=verified(png,650_000)
            require(raw_art[:16]==b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR","not the canonical PNG type")
            w,h=struct.unpack_from(">II",raw_art,16)
            require(w==256 and h>0 and h%32==0,"wrong palette PNG dimensions")
            slots[role]=(slot,digest(serialize(p)),digest(p.attrs["@passages"].data),
                         digest(p.attrs["@terrain_tags"].data),digest(raw_art))
        for key,(symbol,role) in MAPS.items():
            mid=int(key)
            prior=mref[key]
            rel=f"Data/Map{mid}.rxdata"
            raw=verified(rel,700_000)
            value=loads(raw)
            row=deepcopy(indices[mid])
            require(isinstance(value,RubyObject) and value.name=="RPG::Map" and
                    (prior["symbol"],prior["role"])==(symbol,role) and
                    value.attrs.get("@events")=={} and value.attrs.get("@encounter_list")==[],
                    "source ownership or terrain-only scope differs: "+rel)
            slot,pal_sha,pass_sha,tags_sha,art_sha=slots[role]
            require(value.attrs.get("@tileset_id")==slot and
                    [prior[x] for x in ("palette_normalized_role_sha256","collision_sha256",
                                        "terrain_tags_sha256","art_sha256")]==[pal_sha,pass_sha,tags_sha,art_sha],
                    "palette, collision or graphics not the reconstructed donor: "+rel)
            require(row.attrs.get("@name")==symbol.encode() and row.attrs.get("@parent_id")==0 and
                    type(row.attrs.get("@order")) is int and row.attrs["@order"]>0,
                    "map index owner differs: "+rel)
            row.attrs["@order"]=mid
            value.attrs["@tileset_id"]=int(role)
            norm=serialize(value)
            require(len(norm)==prior["map_normalized_role_size"] and
                    digest(norm)==prior["map_normalized_role_sha256"] and
                    digest(serialize(row))==prior["mapinfo_normalized_order_sha256"],
                    "role-normalized preimage differs: "+rel)
            result["maps"][key]={"owner":symbol,"palette_role":role,"joined_palette_slot":slot,
                                  "raw_sha256":digest(raw),"protected_boundary":mid in PROTECTED}
        no_marker(stage)
        require(receipt_at(root,receipt_sha256)==d,"source authority changed while read")
        result["joined_table_sha256"]={k:files[k] for k in (meta,defs)}
        result["protected_boundaries"]=[5094,5124]
        # This output is evidence only: a later writer must recheck all bytes.
        return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bench_parent",type=Path)
    p.add_argument("--receipt-sha256",required=True)
    args=p.parse_args()
    try:
        report=inspect(args.bench_parent,args.receipt_sha256,load_reference(),canonical_serializer())
    except (OSError,ValueError,TypeError,KeyError,AttributeError,struct.error) as e:
        p.exit(1,f"IB02 preimage refused: {e}\n")
    print(json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
