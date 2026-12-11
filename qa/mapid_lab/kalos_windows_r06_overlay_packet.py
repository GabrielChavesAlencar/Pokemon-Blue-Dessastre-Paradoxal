"""Join the R06 source witnesses to the exact compiled R05 baseline in a scratch packet.

This never writes into the game. The candidate maps are not release-ready:
their approved dry grid is proved, but the full terrain and actor bindings are not.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json

from scripts.mapid_windows.deployment import need, plain
from scripts.regions.stage import serialize
from server.ruby_marshal import loads

R05_REDIRECT = "538163997e393b872ee3034077526f2a526bea21260e52597fc3ae758edd2dff"
QA_PALETTE = "d8eba09d535aeb535423ef712d5d7d934f03afaacc1afed4923e3007f6285267"
MAPS = {
    5022: (1, "6a58c90bd6a5c765b88a8d6ad74d8397693ea8f8b808c212ba506f6eba370f56"),
    5106: (2, "5a6d04c3fe05234a5c1f0694d0d963902ff13d133d927237c3f127f62d0ab596"),
    5111: (4, "4c35c55ad1e9b66c55e9fda0d2a033131495c825e7342041ae86b839ce70d58b"),
    5112: (5, "64f19a581ff97bc172e1c1531c3a983763a26d948b925c959039e2c510c44e8b"),
    5139: (6, "a653246dc3edc65cc17c9583d7801e9f73cf91f5080d9ad20e703a128811f117"),
}
ALLOWED = {5022:{1,2,3},5106:{1},5111:{1,2},5112:{1,2},5139:{1,401}}

def h(raw):
    return sha256(raw).hexdigest()

def put(out, rel, raw):
    p = out / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    need(p.resolve().is_relative_to(out) and not p.exists(), "candidate output not new")
    with p.open("xb") as stream:
        stream.write(raw)
    need(p.read_bytes() == raw, "candidate write readback failed")
    return h(raw)

def stage(scratch, packet, raw, redirect, bundle):
    """Requires caller's hosted-run, archive, and actual game preimage checks."""
    scratch = scratch.resolve(strict=True)
    packet = packet.resolve(strict=True)
    need(h(redirect) == R05_REDIRECT and scratch.is_dir() and packet.is_dir(),
         "authenticated seam or packet missing")
    base = loads(raw["Data/Tilesets.rxdata"])
    before = loads(raw["Data/MapInfos.rxdata"])
    qa = plain(packet/"QA_Tilesets.rxdata").read_bytes()
    need(len(base) == 220 and len(before) == 991 and h(qa) == QA_PALETTE, "wrong base or projection palette")
    original_qa = loads(qa)
    need(len(original_qa) == 7 and original_qa[0] is None, "QA palette extent")
    combined = deepcopy(base)
    data = {"Data/Map5110.rxdata": redirect}
    atlases = {}
    for mid, (owner, digest) in MAPS.items():
        rel = f"Data/Map{mid}.rxdata"
        need(mid in before and rel in raw, "changed map not registered on proven base")
        blob = plain(packet/f"QA_Map{mid}.rxdata").read_bytes()
        need(h(blob) == digest, "projected QA map does not match Linux RGSS witness")
        qa_map, old = loads(blob), loads(raw[rel])
        t = deepcopy(original_qa[owner])
        need(qa_map.attrs["@tileset_id"] == owner and t.attrs["@id"] == owner and
             set(qa_map.attrs["@events"]) == ALLOWED[mid], "candidate event or tileset scope changed")
        need(set(old.attrs["@events"]) <= ({1} if mid == 5022 else set()), "existing acts would be lost")
        draft = deepcopy(old)
        for attr in ("@width","@height","@data","@events"):
            draft.attrs[attr] = deepcopy(qa_map.attrs[attr])
        t.attrs["@id"] = draft.attrs["@tileset_id"] = len(combined)
        combined.append(t)
        art = plain(packet/f"QA_Kalos_R06_{mid}.png").read_bytes()
        need(art[:8] == b"\x89PNG\r\n\x1a\n", "tileset image missing")
        atlases[f"Graphics/Tilesets/QA_Kalos_R06_{mid}.png"] = art
        data[rel] = serialize(draft,bundle.EVENT_CLASSES)
    need(combined[:220] == base and len(combined) == 225 and len(data) == 6,
         "existing map or palette owners changed")
    data["Data/Tilesets.rxdata"] = serialize(combined)
    need(loads(data["Data/Tilesets.rxdata"]) == combined, "palette failed readback")
    out = (scratch/"kalos-r06-overlay-packet").resolve()
    need(out.parent == scratch and not out.exists(), "R06 scratch already occupied")
    out.mkdir()
    written = {rel:put(out,rel,content) for rel,content in sorted({**data,**atlases}.items())}
    receipt = {"old_tilesets_preserved":220,"assigned_tilesets":[220,221,222,223,224],
               "map_count":len(before),"index_changed":False,"original_r05_map_retained":True,
               "new_geometry_maps":list(MAPS),"hashes":written,
               "game_writes":0,"mount_allowed":False,"native_r06":False,"installed":False}
    put(out,"receipt.json",(json.dumps(receipt,sort_keys=True)+"\n").encode())
    print("MAPID_WINDOWS_KALOS_R06_OVERLAY_PACKET_OK "+json.dumps(receipt,sort_keys=True),flush=True)
    return receipt
