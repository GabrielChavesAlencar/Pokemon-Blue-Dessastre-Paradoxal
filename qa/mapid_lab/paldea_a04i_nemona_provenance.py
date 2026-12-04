"""Read/authenticate exact A04i Decades assets; output metadata only."""
import argparse
import binascii
import hashlib
import json
from pathlib import Path
import re
import struct
import urllib.request

MARKER="MAPID_PALDEA_A04I_NEMONA_DECADES_PROVENANCE_OK"
SPEC="paldea_a04i_nemona_provenance.json"
ROOT="https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/ff6091b23603b3298ad72a7584b02a51e1d01c0e/"
LOCKED=json.loads('''{"schema":"blue-mapid-paldea-a04i-nemona-provenance-v1","scope":"source_only_do_not_mount_or_redistribute","repo":"HazyCrazy/Pokemon-Decades","commit":"ff6091b23603b3298ad72a7584b02a51e1d01c0e","assets":[{"role":"overworld_4x4","path":"Graphics/Characters/NPC_SV_Nemona.png","git_blob":"32ec094f4e4e537c5b30d338d6a68fd6da6f95e7","bytes":8221,"sha256":"3652ab23c28b811a206146ed4b4bf0c57a19d0f27b7cd9d928a1db72f623d3b3","width":256,"height":256},{"role":"battle_portrait","path":"Graphics/Trainers/PALDEAN_SV_NEMONA.png","git_blob":"40b3b1401b756c80486992016ddeae3d3b30d6d5","bytes":2570,"sha256":"e362e8c21874cf85414c542866f55eefae26c0fe7c4151e959931053ae61749f","width":160,"height":160},{"role":"trainer_type","path":"PBS/trainer_types_CTPBS.txt","git_blob":"efe1085d4e5d8195bac3f3b8be1eb90ad41563ba","bytes":84462,"sha256":"8b820df086873021f9afe8bf9d29e584d9b9612b15ef3ca7473052a3c1b296f2"},{"role":"upstream_credits","path":"Credits.txt","git_blob":"0c62eb9c112364b9589e9e64793b60397ff2faef","bytes":76002,"sha256":"99875ea0c8b0cb9b059f11896bc91cb3b166e60091211149c9c94359f75453af"}],"type_label":"PALDEAN_SV_NEMONA","tested_scene":false,"placed":false,"redistribute":false}''')
PNG_SIGNATURE=b"\x89PNG\r\n\x1a\n"


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def validate(spec):
    need(spec==LOCKED,"wrong Decades revision, role, hash or permission scope")


def verify_digest(raw,item):
    need(type(raw) is bytes and len(raw)==item["bytes"],"unexpected donor length or type")
    git=b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw
    need(hashlib.sha256(raw).hexdigest()==item["sha256"] and hashlib.sha1(git).hexdigest()==item["git_blob"],
         "asset differs from the pinned Decades Git object")
    return hashlib.sha256(raw).hexdigest()


def verify_png(raw,height,width):
    need(raw.startswith(PNG_SIGNATURE),"unexpected PNG header")
    i=8
    seen=[]
    while i<len(raw):
        need(i+12<=len(raw),"truncated PNG")
        count=int.from_bytes(raw[i:i+4],"big")
        typ=raw[i+4:i+8]
        end=i+8+count
        need(end+4<=len(raw),"invalid PNG chunk length")
        body=raw[i+8:end]
        need(int.from_bytes(raw[end:end+4],"big")==binascii.crc32(typ+body),"PNG chunk CRC mismatch")
        if not seen:
            need(typ==b"IHDR" and len(body)==13 and struct.unpack(">IIBBBBB",body)==
                 (width,height,8,6,0,0,0),"unexpected sprite dimensions/PNG color mode")
        seen.append(typ)
        i=end+4
        if typ==b"IEND":
            break
    need(i==len(raw) and seen[-1:]==[b"IEND"] and seen.count(b"IHDR")==1 and b"IDAT" in seen,
         "incomplete PNG or trailing data")


def verify_type(raw,label):
    text=raw.decode("utf-8-sig").replace("\\r\\n","\\n")
    sections=list(re.finditer(r"(?m)^\s*\[([^\r\n\]]+)\][ \t]*$",text))
    matches=[i for i,row in enumerate(sections) if row.group(1)==label]
    need(len(matches)==1,"wrong or duplicated pinned trainer type")
    i=matches[0]
    fields=text[sections[i].end():sections[i+1].start() if i+1<len(sections) else len(text)]
    needed=("Name = Paldea's Champion Rank Pokemon Trainer","Gender = Female","SkillLevel = 100")
    need(all(k in [line.strip() for line in fields.splitlines()] for k in needed),"donor type no longer maps to the reviewed art role")
    return label


def audit(spec,fetch_bytes):
    validate(spec)
    proof=[]
    for item in spec["assets"]:
        raw=fetch_bytes(item)
        verify_digest(raw,item)
        role=item["role"]
        if role in ("overworld_4x4","battle_portrait"):
            verify_png(raw,item["height"],item["width"])
            if role=="overworld_4x4":
                need(item["width"]%4==item["height"]%4==0,"wrong map sheet grid")
        elif role=="trainer_type":
            verify_type(raw,spec["type_label"])
        else:
            need(role=="upstream_credits" and "Trainer Sprites" in raw.decode("utf-8-sig"),
                 "missing expected upstream credit ledger")
        proof.append(dict(item))
    return dict(marker=MARKER,commit=spec["commit"],verified_roles=proof,files_written=0,
          images_redistributed=0,battle_or_overworld_actor_activated=False,license_inferred=False)


def local_inputs():
    return json.loads(Path(__file__).with_name(SPEC).read_text(encoding="utf-8"))


def raw_fetch(item):
    uri=ROOT+item["path"]
    request=urllib.request.Request(uri,headers={"User-Agent":"BlueMapID-Paldea-Source-QA"})
    with urllib.request.urlopen(request,timeout=15) as response:
        need(response.geturl()==uri,"unexpected source redirect")
        return response.read(item["bytes"]+1)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--verify-pinned-source",required=True,action="store_true")
    p.parse_args()
    print(json.dumps(audit(local_inputs(),raw_fetch),sort_keys=True))
