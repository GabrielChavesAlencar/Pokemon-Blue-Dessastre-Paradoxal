"""Fail-closed Lacey asset proof. Never downloads or copies media."""
import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path, PurePosixPath
import re
import struct
import sys
from PIL import Image

PATHS={
    "battle":"Audio/BGM/MapID_SV_BB_Elite_Four_Battle.ogg",
    "victory":"Audio/BGM/MapID_SV_BB_Elite_Four_Victory.ogg",
    "trainer":"Graphics/Trainers/PALDEA_QA_BB_LACEY_ELITE.png",
    "character":"Graphics/Characters/trainer_PALDEA_QA_BB_LACEY_ELITE.png",
}
SOURCE_KEYS={"repository","commit","source_path","git_blob","sha256","size"}
APPROVED_REF=re.compile(r"^github:[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}$")
REPO=re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
DIGEST=lambda s,n:type(s)==str and re.fullmatch(rf"[0-9a-f]{{{n}}}",s) is not None

def safe_target(root,rel):
    p=root
    for part in PurePosixPath(rel).parts:
        p=p/part
        if p.is_symlink():
            raise ValueError("symbolic link in canonical asset path")
    if p.is_file():
        sibling=[x for x in p.parent.iterdir() if x.stem.casefold()==p.stem.casefold()]
        if sibling!=[p]:
            raise ValueError("ambiguous alias or alternate file extension")
    return p

def audio_duration(body):
    if len(body)<64: raise ValueError("truncated Ogg")
    off=0
    last=-1
    rate=None
    serial=None
    eos=False
    pages=0
    while off<len(body):
        if off+27>len(body) or body[off:off+5]!=b"OggS\0" or eos:
            raise ValueError("invalid or chained Ogg page")
        flag=body[off+5]
        granule,sid,seq=struct.unpack_from("<QII",body,off+6)
        n=body[off+26]
        head=off+27+n
        if head>len(body):raise ValueError("invalid Ogg lacing")
        end=head+sum(body[off+27:head])
        if end>len(body) or seq!=pages or (serial is not None and sid!=serial):
            raise ValueError("incomplete Vorbis stream")
        if serial is None:
            serial=sid
            if not (flag&2) or body[head:head+7]!=b"\x01vorbis" or end<head+30:
                raise ValueError("requires Vorbis identification packet")
            rate=struct.unpack_from("<I",body,head+12)[0]
            if rate not in (22050,32000,44100,48000) or body[head+11] not in (1,2):
                raise ValueError("unsupported sample rate or channels")
        if granule!=2**64-1:
            if granule<last:raise ValueError("invalid sample positions")
            last=granule
        eos=bool(flag&4)
        off=end
        pages+=1
    if not eos or last<=0:raise ValueError("missing Vorbis end of stream")
    return last/rate

def check_payload(key,asset,body):
    if key in ("battle","victory"):
        seconds=audio_duration(body)
        low,high=(100,420) if key=="battle" else (20,55)
        if not low<=seconds<=high:raise ValueError("wrong cue duration")
        return {"seconds":round(seconds,3)}
    with Image.open(asset) as img:
        if img.format!="PNG" or getattr(img,"n_frames",1)!=1:
            raise ValueError("requires static PNG")
        if max(img.size)>1024 or min(img.size)<32:
            raise ValueError("sprite size outside native range")
        alpha=img.convert("RGBA").getchannel("A")
        if alpha.getextrema()!=(0,255):
            raise ValueError("missing transparency or sprite pixels")
        if key=="character" and (img.width%4 or img.height%4 or
             any(not alpha.crop((x,y,x+img.width//4,y+img.height//4)).getbbox()
                 for y in range(0,img.height,img.height//4) for x in range(0,img.width,img.width//4))):
            raise ValueError("expected a complete 4 x 4 overworld sprite sheet")
        return {"width":img.width,"height":img.height}

def audit(root,contract):
    require_keys={"schema","league_member","status","approval_ref","required","source_audit"}
    if set(contract)!=require_keys or contract["schema"]!=1 or contract["league_member"]!="lacey" or not (
       type(contract["required"]) is dict and set(contract["required"])==set(PATHS)):
        raise ValueError("changed Lacey media contract")
    approved=contract["status"]=="approved" and type(contract["approval_ref"])==str and bool(
        APPROVED_REF.fullmatch(contract["approval_ref"]))
    if not approved and (contract["status"]!="sealed" or contract["approval_ref"] is not None):
        raise ValueError("missing explicit source authorization")
    result={}
    hashes=set()
    for key,rel in PATHS.items():
        row=contract["required"][key]
        if set(row)!={"target","accepted"} or row["target"]!=rel:
            raise ValueError("noncanonical Lacey media path")
        pin=row["accepted"]
        try:
            asset=safe_target(root,rel)
            if not asset.is_file():
                raise ValueError("missing canonical file")
            if not approved or type(pin)!=dict or set(pin)!=SOURCE_KEYS:
                raise ValueError("asset has no approved provenance pin")
            source=PurePosixPath(pin["source_path"])
            if source.is_absolute() or ".." in source.parts or not source.parts or not REPO.fullmatch(pin["repository"]) or not (
                    DIGEST(pin["commit"],40) and DIGEST(pin["git_blob"],40) and DIGEST(pin["sha256"],64)) or (
                    type(pin["size"])!=int or not 64<=pin["size"]<=16*1024*1024):
                raise ValueError("invalid immutable provenance")
            if asset.stat().st_size!=pin["size"]:raise ValueError("wrong file length")
            body=asset.read_bytes()
            digest=sha256(body).hexdigest()
            blob=sha1(f"blob {len(body)}\0".encode()+body).hexdigest()
            if (digest,blob)!=(pin["sha256"],pin["git_blob"]) or digest in hashes:
                raise ValueError("wrong media bytes or duplicate cue/graphic")
            hashes.add(digest)
            result[key]={"target":rel,"verified":True,"sha256":digest,**check_payload(key,asset,body)}
        except (OSError,ValueError,TypeError) as exc:
            result[key]={"target":rel,"verified":False,"reason":str(exc)}
    return {"lacey_media_armed":approved and all(r["verified"] for r in result.values()),
            "audible_gameplay_verified":False,"files":result}

def manifest_ruby(report):
    if not report["lacey_media_armed"]:
        raise ValueError("no media manifest without all four exact, approved assets")
    values={k:PurePosixPath(v).stem for k,v in PATHS.items() if k!="character"}
    opts=", ".join(f'{k}:{json.dumps(v)}.freeze' for k,v in values.items())
    return "BLUE_PALDEA_BB_BATTLE_MEDIA={lacey:{"+opts+"}.freeze}.freeze\n"

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--contract",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--emit-ruby",type=Path)
    a=p.parse_args()
    report=audit(a.root.resolve(strict=True),json.loads(a.contract.read_bytes()))
    with a.report.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    if a.emit_ruby:
        content=manifest_ruby(report)
        with a.emit_ruby.open("x",encoding="utf-8") as f:f.write(content)
    print("PALDEA_LACEY_MEDIA_AUDIT","approved" if report["lacey_media_armed"] else "sealed",
          sum(f["verified"] for f in report["files"].values()),"/",len(PATHS))
