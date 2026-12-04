"""Portable SR03/SR04 reconstruction and outdoor-only audit, not installation."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.error import HTTPError, URLError
import time

from sinnoh_lab_author_stage import compose
from sinnoh_lab_authored_stage import construct
from sinnoh_lab_provenance import MARKER
from sinnoh_source_download import (
    PACKS, SIZES, decrypt_ctr, mega_key, mega_url, provider_open, retry_download,
    PAGES, TRANSIENT_HTTP, redirect_location, stream_to_file, verified_archive,
)
from sinnoh_physical_prologue_crosswalk import audit_sources, loads, need, walk_component
from sinnoh_physical_prologue_evidence import load
import sinnoh_private_visual as original

HEAD_REF = "refs/heads/qa/mapid-sinnoh-physical-prologue-terrain"
REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
PROOF = "MAPID_SINNOH_PHYSICAL_PROLOGUE_EXACT_OUTDOOR_TERRAIN_OK"
OUTDOOR = (3002, 3004, 3005, 3009)
LAKE = 3005


def prefixed_report(path, name, marker):
    result = load(path/name)
    need(result["marker"] == marker, f"unexpected upstream marker: {name}")
    return result


def encrypt_ecb(key, data):
    # The author publishes the MEGA file key. Never print it or the signed URL.
    need(len(key)==16 and len(data)%16==0, "AES ECB block input")
    result = subprocess.run(["/usr/bin/openssl","enc","-aes-128-ecb","-K",key.hex(),
                             "-nopad","-nosalt"],input=data,capture_output=True,timeout=30,check=False)
    need(result.returncode==0 and len(result.stdout)==len(data),"Linux AES primitive failed")
    return result.stdout


def retry_pause(seconds):
    if seconds >= 20:
        raise TimeoutError("official provider bounded retries exhausted")
    time.sleep(seconds)


def fetch_maps(kind, output):
    need(kind=="maps", "only original map archive authorized")
    # Both URLs are the same author's resource, already in source_download.
    # Try the short official path first and then the slug on transient errors.
    location=None
    for idx,page in enumerate(reversed(PAGES[kind]),1):
        try:
            print(f"SINNOH exact source page {idx}/2",flush=True)
            location=redirect_location(page,kind)
        except (URLError, TimeoutError, ConnectionError) as exc:
            if isinstance(exc,HTTPError) and exc.code not in TRANSIENT_HTTP:
                raise
            print(f"SINNOH source page {idx}/2 transient: {type(exc).__name__}",flush=True)
        if location:
            break
    if location is None:
        raise TimeoutError("both verified paths to the original author unavailable")
    key,nonce=mega_key(location)
    print("SINNOH exact official MEGA identity confirmed",flush=True)
    with provider_open(mega_url(),kind) as response:
        stream_to_file(response,output,kind,lambda offset,data:
                       decrypt_ctr(lambda blocks: encrypt_ecb(key,blocks),nonce,offset,data))


def check_outdoor(stage, fingerprints):
    plan=audit_sources()
    def take(rel):
        p=stage/rel
        need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<2_000_000,
             "expected exact scratch terrain object: "+rel)
        raw=p.read_bytes()
        need(hashlib.sha256(raw).hexdigest()==fingerprints.get(rel), "SR04/SR05 geometry drift: "+rel)
        return loads(raw)
    index=take("Data/MapInfos.rxdata")
    tiles=take("Data/Tilesets.rxdata")
    worlds={}
    for role, row in plan["map_crosswalk"].items():
        mid=row["id"]
        m=take(f"Data/Map{mid}.rxdata")
        a=m.attrs
        need(m.name=="RPG::Map" and index[mid].attrs["@name"].decode("ascii")==row["title"]
             and [a["@width"],a["@height"]]==row["size"] and a["@events"]=={}
             and a["@encounter_list"]==[], "not exact pre-event terrain "+role)
        palette=tiles[a["@tileset_id"]].attrs
        need(palette["@tileset_name"].decode("ascii")==row["tileset"], "unexpected palette "+role)
        if mid in OUTDOOR:
            worlds[mid]=(a,palette,row["size"])
    front=plan["terrain_frontiers"]
    lanes=front["lakefront_action_lanes"]
    # 3002 uses the existing test installation's native Twinleaf landing.
    # R201 and Lake seeds come from the official source author adapter.
    seed={3002:(18,18),3004:(16,28),3005:(44,43),3009:tuple(lanes[0]["outside_arrival"][1:])}
    need(seed[3004]==original.SEEDS["SINNOH_ROUTE_201"] and seed[3005]==original.SEEDS["SINNOH_LAKE_VERITY"],
         "source seeds drifted")
    targets={
        3002:[(18,1)],
        3004:[],
        3005:[(45,40),(44,38),(45,38),(46,38)],
        3009:[],
    }
    for lane in lanes:
        for mid,x,y in lane.values():
            targets[mid].append((x,y))
    for mid in OUTDOOR:
        try:
            a,palette,_=worlds[mid]
            worlds[mid]=(*worlds[mid],walk_component(a,palette,seed[mid],targets[mid]))
        except ValueError as exc:
            raise ValueError(f"static conservative terrain gate MapID {mid}: {exc}") from None

    def overlap(edge):
        a,da,oa,b,db,ob=edge
        return sorted(original.edge_axis(worlds[a][3],worlds[a][2],da,oa)&
                      original.edge_axis(worlds[b][3],worlds[b][2],db,ob))
    allowed=[front[k] for k in ("south_twinleaf_to_route201","lakefront_to_route201")]
    verified=[{"edge":edge,"shared_axis":overlap(edge)} for edge in allowed]
    need(all(e["shared_axis"] for e in verified), "authored seam missing from exact terrain model")
    denied=[(LAKE,"S",36,3009,"N",0),(LAKE,"E",46,3004,"W",0)]
    need(not any(overlap(edge) for edge in denied), "a blocked forest/water seam became reachable")
    return {"marker":PROOF,"geometry_fingerprints":fingerprints,
            "scope":"exact_terrain_static_only","outdoor_maps":list(OUTDOOR),
            "open_seam_candidates":verified,"visual_edges_not_crossable":denied,
            "event_lanes_candidates":lanes,"reachable_cells":{mid:len(worlds[mid][3]) for mid in OUTDOOR},
            "event_anchors_candidate_only":len(targets[LAKE])-2*len(lanes),
            "effects":{"files_installed":0,"events_inserted":0,"engine_started":False,
                       "game_approval":False,"saves_touched":0}}


def run(artifact_dir, *, expected_ref=HEAD_REF, after_audit=None):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(sys.platform=="linux" and os.environ.get("GITHUB_ACTIONS")=="true"
         and os.environ.get("GITHUB_REPOSITORY")==REPO and os.environ.get("GITHUB_REF")==expected_ref
         and (expected_ref==HEAD_REF and after_audit is None or
              expected_ref in {"refs/heads/qa/mapid-sinnoh-physical-prologue-scene",
                               "refs/heads/qa/mapid-sinnoh-physical-prologue-home",
                               "refs/heads/qa/mapid-sinnoh-physical-prologue-combined",
                               "refs/heads/qa/mapid-sinnoh-integrated-palette-bridge"} and callable(after_audit))
         and artifact_dir.resolve(strict=True).parent==runner and artifact_dir.name=="sinnoh-terrain-receipts",
         "Linux replay requires the isolated hosted scratch lane")
    out=runner/"sinnoh-exact-outdoor-terrain.json"
    need(not os.path.lexists(out),"fresh detached QA report required")
    tmp=artifact_dir
    sr02=prefixed_report(tmp,"blue-mapid-sr02.json",MARKER)
    auth=prefixed_report(tmp,"sinnoh-prologue-provenance.json",
                         "MAPID_SINNOH_PHYSICAL_PROLOGUE_PROVENANCE_READY")
    need(sr02["exact_original_archive_sha256"]==PACKS["maps"][1]
         and sr02["source_original_verified"]==128 and sr02["authored_builder_refs"]==16
         and sr02["terrain_staged"]==0 and sr02["events_imported"] is False
         and auth["source_authority"]=="terrain_and_art_only"
         and auth["native_opening_actions_proved"]==0 and auth["approved_for_install"] is False,
         "receipt is not the guarded terrain-only ancestor")
    need(encrypt_ecb(bytes.fromhex("000102030405060708090a0b0c0d0e0f"),
                       bytes.fromhex("00112233445566778899aabbccddeeff"))==bytes.fromhex("69c4e0d86a7b0430d8cdb78070b4c55a"), "Linux AES self-test failed")
    with tempfile.TemporaryDirectory(dir=runner,prefix="mapid-sinnoh-exact-") as scratch:
        work=Path(scratch)
        archive=work/PACKS["maps"][0]
        try:
            with archive.open("xb") as f:
                retry_download("maps",f,fetch=fetch_maps,pause=retry_pause)
        except Exception as exc:
            # Do not disclose temporary provider URLs in exception chains.
            raise RuntimeError("Official exact Sinnoh archive unavailable: "+type(exc).__name__) from None
        need(archive.stat().st_size==SIZES["maps"],"original archive size drift")
        with verified_archive(archive,"maps"):
            pass
        old=compose(archive,sr02,work/"terrain")
        construct(work,sr02,old)
        result=check_outdoor(work/"terrain",auth["geometry_fingerprints"])
        if after_audit is not None:
            after_audit(work/"terrain",artifact_dir,result,auth)
    with out.open("x",encoding="utf8") as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write("\n")
    print(PROOF,"maps=4 seams=2 lanes=2 events=0 native=0 installed=0")


if __name__ == "__main__":
    run(Path(sys.argv[1]))
