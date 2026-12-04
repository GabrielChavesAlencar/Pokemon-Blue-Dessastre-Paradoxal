"""Pin existing hosted terrain reports and stock sprite bytes. No engine/mounting."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import struct
import zlib

from sinnoh_physical_prologue_crosswalk import audit_sources, need

DONOR = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
SHOT = {"mother":("NPC_DPP_Johanna.png","8cf09e23ec5bdc151597ea6fac03e846fabf77b9","SN_NPC_MOTHER"),
        "barry":("NPC_DPP_Barry.png","6d1bdb1f0a1fa932ceb738056c52a2eb5ab837fd","SN_NPC_BARRY_INTRO"),
        "rowan":("NPC_DPP_Rowan.png","c001e01eaf438ee61a15c8acb4f8ed5af6095946","SN_NPC_ROWAN_BRIEFCASE"),
        "ball":("Object ball.png","75bea291f75b6ce2ba9c03fd93cc9c060a9b9e7b",
                "SN_BALL_{TURTWIG,CHIMCHAR,PIPLUP}")}
MARKER = "MAPID_SINNOH_PHYSICAL_PROLOGUE_PROVENANCE_READY"
RUNS = (46906656010,46908928894)


def load(path):
    need(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size < 500000,
         "expected a small owned runner report")
    return json.loads(path.read_bytes())


def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest()


def png_pose(raw):
    """Check a real, visible Down/first frame of a stock 4×4 PNG sheet, not renderer QA."""
    need(raw[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG")
    pos=8; compressed=[]; pal=b""; trans=b""; info=None
    while pos+12<=len(raw):
        n,kind=struct.unpack_from(">I4s",raw,pos)
        end=pos+8+n
        need(end+4<=len(raw),"short PNG chunk")
        data=raw[pos+8:end]
        need((zlib.crc32(kind+data)&0xffffffff)==struct.unpack_from(">I",raw,end)[0],"PNG CRT")
        pos=end+4
        if kind==b"IHDR": info=struct.unpack(">IIBBBBB",data)
        elif kind==b"IDAT": compressed.append(data)
        elif kind==b"PLTE": pal=data
        elif kind==b"tRNS": trans=data
        elif kind==b"IEND": break
    need(info is not None,"missing PNG geometry")
    w,h,bit,kind,c,f,i = info
    need(8<=w<=1024 and 8<=h<=1024 and w%4==h%4==0 and not any((c,f,i)),"not a non-interlaced RPG 4x4 charset")
    channels={0:1,2:3,3:1,4:2,6:4}.get(kind)
    need(channels is not None and (bit==8 or kind in (0,3) and bit in (1,2,4)),"unreviewed PNG mode")
    pitch=(w*channels*bit+7)//8; stride=max(1,(channels*bit+7)//8)
    data=zlib.decompress(b"".join(compressed))
    need(len(data)==(pitch+1)*h,"unexpected PNG scanlines")
    previous=[0]*pitch; visible=0
    def paeth(a,b,c):
        p=a+b-c
        da,db,dc=abs(p-a),abs(p-b),abs(p-c)
        return a if da<=db and da<=dc else b if db<=dc else c
    for y in range(h//4):
        p=y*(pitch+1); code=data[p]; row=list(data[p+1:p+1+pitch])
        need(code in (0,1,2,3,4),"invalid filter")
        for x in range(pitch):
            left=row[x-stride] if x>=stride else 0
            up=previous[x]; corner=previous[x-stride] if x>=stride else 0
            row[x]=(row[x]+(0,left,up,(left+up)//2,paeth(left,up,corner))[code])&255
        previous=row
        for x in range(w//4):
            if kind in (4,6):
                alpha=row[x*channels+channels-1]
            elif kind in (0,3):
                j=x*bit; value=(row[j//8]>>(8-bit-j%8))&((1<<bit)-1)
                if kind==3:
                    need(value*3+2<len(pal),"pixel outside indexed palette")
                    alpha=trans[value] if value<len(trans) else 255
                else:
                    alpha=0 if trans and value==struct.unpack(">H",trans)[0] else 255
            else:
                rgb=tuple(row[x*3:x*3+3])
                alpha=0 if trans and rgb==struct.unpack(">3H",trans) else 255
            visible += (alpha>0)
    need(visible>0,"first down pose is blank")
    return {"frame_width":w//4,"frame_height":h//4,"direction":2,"pattern":0,"nontransparent_pixels":visible}


def report(sr04,sr05,native,artdir):
    owner=audit_sources()
    need(sr04["marker"] == sr05["marker"] == "MAPID_SINNOH_SR04_144_TERRAINS_WITH_16_AUTHORED_STAGED_OK" and
         sr04["original_staged"] == sr05["original_staged"] == 128 and
         sr04["stock_preserved"] == sr05["stock_preserved"] == 207 and
         sr04["campaign_events_imported"] is sr05["campaign_events_imported"] is False and
         sr04["native_tested"] is sr05["native_tested"] is False,
         "old report not a clean terrain report")
    wanted={v["id"] for v in owner["map_crosswalk"].values()}
    keys={"Data/MapInfos.rxdata","Data/Tilesets.rxdata",*(f"Data/Map{i}.rxdata" for i in wanted)}
    hashes={k:sr04["file_sha256"][k] for k in keys}
    need(hashes=={k:sr05["file_sha256"][k] for k in keys} and all(len(h)==64 for h in hashes.values()),
         "SR04/SR05 bytes do not agree for the prologue")
    need(native["marker"]=="MAPID_SINNOH_SR05_NATIVE_144_TERRAIN_LOADS_OK" and
         set(native["loaded_ids"])==set(range(3000,3144)) and wanted<=set(native["loaded_ids"]),
         "unexpected SR05 native witness")
    sprites={}
    for key,(name,blob,callback_key) in SHOT.items():
        obj=load(artdir/(key+".json"))
        need(obj["sha"]==blob and obj["encoding"]=="base64","stock sprite Git object mismatches")
        raw=base64.b64decode("".join(obj["content"].splitlines()),validate=True)
        need(0<len(raw)<200000 and obj["size"]==len(raw) and git_blob(raw)==blob,
             "stock sprite bytes mismatched")
        sprites[key]={"path":"Graphics/Characters/"+name,"git_blob":blob,
                      "sha256":hashlib.sha256(raw).hexdigest(),"event_contract":callback_key,
                      "pose":png_pose(raw),"runtime_render_observed":False}
    return {"marker":MARKER,"stock_donor":DONOR,"validated_runs":list(RUNS),
            "geometry_fingerprints":dict(sorted(hashes.items())),"sprites":sprites,
            "source_authority":"terrain_and_art_only","game_exe_executed_by_this_job":False,
            "native_opening_actions_proved":0,"approved_for_install":False}


if __name__=="__main__":
    a=argparse.ArgumentParser()
    for path in ("sr04","sr05","native","arts","output"):
        a.add_argument(path,type=Path)
    ns=a.parse_args()
    result=report(load(ns.sr04),load(ns.sr05),load(ns.native),ns.arts)
    with ns.output.open("x",encoding="utf8") as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write("\n")
    print(MARKER,"owned_maps=7 stock_sheets=4 proven_scene_actions=0 installed=0")
