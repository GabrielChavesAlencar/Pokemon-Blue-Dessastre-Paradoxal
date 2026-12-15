"""Emit data-only overworld declarations for a separately authorized QA mount."""
import argparse, json, re
from hashlib import sha256
from pathlib import Path

from stage_celadon_west_route16 import (
    BASE_FILES, CITY, HASHES, V6_OWNED_IDS, inventory, load, native_connection,
)

CUES = {136: (32, "MUS_ROUTE3"), 137: (15, "MUS_PEWTER"), 138: (40, "MUS_CELADON")}
OFFICIAL_BLOBS = {
    136:"c49959463ba0dcb0bee1cc70fd2b078c51071b55",
    137:"272c358b9a300587bdd0635b90aa4b06118fea00",
    138:"b2a9374c73acc0b33e38d177a94f6b6392c5dec4",
}
TRACK = "Audio/BGM/Blue_Kanto_FRLG_{}.ogg"
DIGEST = re.compile("[0-9a-f]{64}").fullmatch


def demand(ok, message):
    if not ok:
        raise ValueError(message)


def authenticated(root, rel, witness):
    p = root/rel
    demand(bool(DIGEST(witness)) and p.is_file() and not p.is_symlink()
           and p.resolve().is_relative_to(root.resolve()),f"Unsafe or unpinned input: {rel}")
    b = p.read_bytes()
    demand(sha256(b).hexdigest()==witness,f"Preimage differs: {rel}")
    return b


def pick_ids(receipt, occupied):
    raw=receipt["new_mapids"]
    demand(set(raw)=={"136","137","138"},"Exact Route 16 source roles required")
    ids={int(s):v for s,v in raw.items()}
    demand(all(type(i) is int and 200<=i<=999 for i in ids.values()),"Foreign MapID")
    demand(len(set(ids.values()))==3 and not set(ids.values())&(occupied|V6_OWNED_IDS|{CITY}),
           "Existing/reserved/duplicate MapID")
    demand(receipt["source_preimages"]=={str(k):v for k,v in HASHES.items()},
           "Exact Route 16 donor preimages required")
    demand(receipt["new_west_connection"]==[CITY,"W",0,ids[136],"E",0] and
           receipt["original_city_unchanged"] is True and receipt["shared_tilesets_unchanged"] is True
           and receipt["existing_region_maps_written"] is False
           and receipt["installed"] is False and receipt["native_gameplay_validated"] is False,
           "Not an appropriate source-only route candidate")
    return ids


def prove_cues(base,candidate,route_pin,audio_root,asset_root,asset_receipt_pin):
    info,disk=inventory(base)
    route=json.loads(authenticated(candidate,"SOURCE_ONLY_NOT_INSTALLABLE.json",route_pin))
    protected=route["protected_preimages"]
    for path in BASE_FILES:
        authenticated(base,path,protected[path])
    ids=pick_ids(route,set(info)|set(disk))
    paths={source:f"Data/Map{mid:03}.rxdata" for source,mid in ids.items()}
    proof=route["candidate_sha256"]
    demand({p for p in proof if re.fullmatch(r"Data/Map\d+\.rxdata",p)}==set(paths.values()),
           "Candidate contains an unexpected native map")
    for path in (*paths.values(),"Data/MapInfos.rxdata","Data/map_connections.dat"):
        authenticated(candidate,path,proof[path])
    target_info=load(candidate/"Data/MapInfos.rxdata")
    demand(set(target_info)==set(info)|set(ids.values()) and all(target_info[k]==v for k,v in info.items()),
           "Candidate index modifies unrelated map identity")
    demand(all(target_info[ids[s]].attrs["@parent_id"]==(CITY if s==136 else ids[136]) for s in ids),
           "Wrong authenticated route ancestry")
    demand(load(candidate/"Data/map_connections.dat")==native_connection(
           load(base/"Data/map_connections.dat"),ids[136]),"Unexpected compiled route seam")
    assets=json.loads(authenticated(asset_root,"receipt.json",asset_receipt_pin))
    demand(assets["soundtrack_by_donor"]=={str(s):spec[0] for s,spec in CUES.items()}
           and assets["sha256"]["32"]=="6296ec387f4536e24b22e7480e689f0bb03981dd7b458a24c72e97c21dbde84e"
           and assets["route_mounted"] is False and assets["battle_audio_changed"] is False,
           "Expected the separate authenticated original audio candidate")
    rows=[]
    for source,mid in sorted(ids.items()):
        number,symbol=CUES[source]
        rel=TRACK.format(number)
        pin=assets["sha256"][str(number)]
        b=authenticated(audio_root,rel,pin)
        demand(b.startswith(b"OggS"),f"Not verified Ogg audio: {rel}")
        rows.append({"map_id":mid,"donor_id":source,"symbol":symbol,"native_map_sha256":proof[paths[source]],
                     "official_map_blob":OFFICIAL_BLOBS[source],"cue":f"Blue_Kanto_FRLG_{number}",
                     "asset_path":rel,"asset_sha256":pin})
    return {"schema":1,"media_verified_against_requested_staging":True,"scope":"overworld_only",
            "source_route_proof_sha256":route_pin,"source_assets_proof_sha256":asset_receipt_pin,
            "rows":rows,"runtime_installed":False,"native_playtest":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","candidate","audio-root","asset-root","out"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--route-pin",required=True)
    p.add_argument("--asset-receipt-pin",required=True)
    a=p.parse_args()
    demand(not a.out.exists() and not any(a.out.resolve().is_relative_to(root.resolve())
        for root in (a.base,a.candidate,a.audio_root,a.asset_root)),"Provide a new independent receipt path")
    proof=prove_cues(a.base,a.candidate,a.route_pin,a.audio_root,a.asset_root,a.asset_receipt_pin)
    with a.out.open("x",encoding="utf-8") as stream:
        stream.write(json.dumps(proof,indent=2)+"\n")


if __name__=="__main__":
    main()
