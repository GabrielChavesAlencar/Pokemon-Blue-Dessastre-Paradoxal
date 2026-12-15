"""Bind the verified 15-track Paldea set to Windows, excluding Android startup code."""
import json
from pathlib import Path
from scripts.mapid_windows.celadon_windows import HERE, check, sha, verified

PLAN = "9f0425797c373d9968378a147d9c7bf8d3e33cd970e7bb00503a6b1199548b50"
TRACKS = (3,4,7,9,10,11,15,19,21,26,27,28,32,39,40)
ENTRY = "Data/MapIDRegional.rb"
HOOK = b'\nload "Data/MapIDPaldeaMusic.rb"\n'


def bind(files, assets):
    plan = json.loads(verified(Path(assets)/"asset-manifest.json",PLAN))
    rows = []
    for num in TRACKS:
        pin = plan[str(num)]
        name = f"Blue_Paldea_SV_{num:03d}.ogg"
        check(pin["name"]==name,"Unexpected Paldea asset")
        raw = verified(Path(assets)/"read-only"/name,pin["sha256"])
        size = len(raw)
        check(size==pin["size"] and size>3072 and raw[:4]==b"OggS",name)
        chunks = b"".join(raw[i:i+1024] for i in (0,(size-1024)//2,size-1024))
        rows.append(f'{num}=>[{size},"{sha(chunks)}"]')
        files["Audio/BGM/"+name] = raw
    script = (HERE/"MapIDPaldeaMusic.rb").read_bytes()
    check(script.count(b"__MAPID_VERIFIED_MEDIA__")==1 and HOOK not in files[ENTRY],"Duplicate audio hook")
    files["Data/MapIDPaldeaMusic.rb"] = script.replace(b"__MAPID_VERIFIED_MEDIA__",("{"+",".join(rows)+"}").encode())
    files[ENTRY] += HOOK
