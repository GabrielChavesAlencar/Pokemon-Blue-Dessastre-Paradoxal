"""Assemble one authenticated Windows activation plan; never run the executable."""
from hashlib import sha256
import json, os, sys
from pathlib import Path
from galar_g02_south_delta import load_checked

ROOT=Path(__file__).resolve().parents[2]
CONTROLLER={"GalarMotostokeCityBridge.rb", "GalarMotostokeFirstVisit.rb", "GalarMotostokeLift.rb",
    "GalarMotostokeEntry.rb", "GalarBudewFirstNight.rb", "GalarMotostokeCeremony.rb", "GalarMotostokeArenaGate.rb",
    "GalarCeremonyTransitBinding.rb", "GalarSouthernCampaignBinding.rb", "GalarMotostokeHopOpponent.rb"}
SOUTH={"GalarSouthTrail.rb", "GalarMeetupGift.rb", "GalarNativeActionTransit.rb"}
MAPS={7002,7038,7039,7042,7101,7102,7103}
def sha(x):return sha256(x).hexdigest()
def enc(x):return (json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode()
def ck(v,m):
    if not v:raise ValueError(m)
def read_receipt(p):
    q=p/"receipt.json"
    ck(q.is_file() and not q.is_symlink() and 0<q.stat().st_size<=65536,"invalid stage receipt")
    raw=q.read_bytes()
    return raw,json.loads(raw)
def stage(world,rail,south,controller,out):
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and all(
       p.resolve().parent==tmp and not p.is_symlink() for p in (world,rail,south,controller,out)),
       "fresh hosted scratch only")
    wr,w=read_receipt(world)
    rr,r=read_receipt(rail)
    sr,s=read_receipt(south)
    cr,c=read_receipt(controller)
    digest=sha(wr)
    ck((w["candidate_maps"]==18 or w["candidate_maps"]==22 and w.get("rekeyed_first_mine") or
        w["candidate_maps"]==24 and w.get("rekeyed_first_mine") and w.get("rekeyed_hulbury") and
        w.get("typed_route5_installed_in_candidate") and not w.get("expanded_boot_permitted")) and w["rekeyed_motostoke"] is True and not any(w[k] for k in (
       "native","mounted","installer","launcher_linked","motostoke_source_armed")) and
       r["world_sha256"]==s["world_sha256"]==c["revision"]==digest and s["rail_seal"]==r["rail"] and
       c["south_source_manifest_sha256"]==sha(sr) and not any(c[k] for k in ("native","actual_execution","installed","installer")) and
       all(d[k] is False for d in (r,s) for k in ("armed","native","installer")),"cohort mismatch")
    ck(set(c["signed_source_pins"])==CONTROLLER and set(s["source_pins"])==SOUTH and
       c["maps"]=={str(i):w["files"][f"Data/Map{i}.rxdata"] for i in MAPS} and
       c["south_actions"]==s["seats"] and c["meetup_gift"]==s["gift_contact"],"wrong southern cohort")
    sources={k:load_checked(controller,k,p) for k,p in c["signed_source_pins"].items()}
    sources.update({k:load_checked(south,k,p) for k,p in s["source_pins"].items()})
    bridge=(ROOT/"scripts/regions/GalarMotostokeActivation.rb").read_bytes()
    mount=enc({**c,"activation_sources":{k:sha(v) for k,v in sources.items()}})
    packet={
        "schema":"galar-g02-motostoke-windows-source-packet-v1","world":digest,"map_count":w["candidate_maps"],
        "rail_activation":sha(rr),"controller_receipt":sha(cr),"motostoke_activation":sha(mount),
        "motostoke_loader":sha(bridge),"required_runtime":"sealed-windows-title-hook",
        "game_opened":False,"installed":False,"installer":False,"save_files":0}
    out.mkdir()
    for k,v in {**sources,"receipt.json":mount,"GalarMotostokeActivation.rb":bridge}.items():(out/k).write_bytes(v)
    (out/"host-packet.json").write_bytes(enc(packet))
    print(f"MAPID_GALAR_G02_MOTOSTOKE_HOST_SOURCE_PACKET_OK maps={w['candidate_maps']} signed_sources=13 native=false saves=0")
if __name__=="__main__":stage(*map(Path,sys.argv[1:]))
