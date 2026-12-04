"""Read-only Sinnoh scene preparation for the already built physical QA game."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from sinnoh_physical_prologue_crosswalk import ROOT, loads, need
from sinnoh_physical_prologue_terrain import check_outdoor
from sinnoh_physical_prologue_evidence import SHOT, git_blob, png_pose
from sinnoh_physical_prologue_scene import bind as verity
from sinnoh_physical_prologue_home import check_and_report as home
from sinnoh_physical_prologue_combined import combine_maps
from sinnoh_integrated_palette_bridge import IB_MARKER, IDS, CONTROL, MAPINFO, TILESETS, integrated_overlay, verify_projection, rel
from sinnoh_physical_prologue_export import ART, SCRIPTS, checked_summary, export_bundle
from scripts.mapid_windows.deployment import all_parents

GRAPH="PBS/map_connections.txt"
PINNED=Path(__file__).with_name("sinnoh_physical_combined.receipt.json")
SCENE_RECEIPT_SHA256="976de6728d8da48751e8e961b5d78d207400b38e42bafb119b6d45ef8073e9a6"
SCENE_ARTIFACT_RUN=47401438123
SCENE_ARTIFACT_ID=15877033820
SCENE_ARTIFACT_SHA256="e08f3d4372532576d07a3c70a7716082b3f6b68bd35825df1bf9b49cab53e92d"
SCENE_ARTIFACT_MEMBER="sinnoh-physical-combined-only.json"
MAX_REPORT=1_000_000


def hash_(raw):
    return sha256(raw).hexdigest()


def safe_path(path):
    return all_parents(Path(path).absolute()).resolve(strict=True)


def read(path, maximum=16_000_000):
    source=safe_path(path)
    need(source.is_file() and 0<source.stat().st_size<=maximum,
         f"{source.name}: expected regular source file with bounded length")
    return source.read_bytes()


def as_json(raw):
    def no_dups(pairs):
        out=dict(pairs)
        need(len(out)==len(pairs),"duplicate JSON fields")
        return out
    result=json.loads(raw,object_pairs_hook=no_dups)
    need(type(result) is dict,"expected report object")
    return result


def canonical(summary):
    return (json.dumps(summary,sort_keys=True,separators=(",",":"))+"\n").encode("ascii")


def checked_scene_receipt(scene_receipt_zip=None):
    raw=read(PINNED,4096)
    need(hash_(raw)==SCENE_RECEIPT_SHA256,"pinned Sinnoh scene receipt drift")
    doc=as_json(raw)
    need(canonical(doc)==raw,"pinned scene metadata is not canonical")
    checked_summary(doc)
    if scene_receipt_zip is not None:
        packed=read(scene_receipt_zip,20000)
        need(hash_(packed)==SCENE_ARTIFACT_SHA256,"Sinnoh scene artifact failed provenance")
        with ZipFile(BytesIO(packed)) as z:
            need(z.namelist()==[SCENE_ARTIFACT_MEMBER] and
                 0<z.getinfo(SCENE_ARTIFACT_MEMBER).file_size<=4096,
                 "non-metadata payload in Sinnoh scene artifact")
            need(canonical(as_json(z.read(SCENE_ARTIFACT_MEMBER)))==raw,
                 "scene artifact does not reproduce the pinned metadata")
    return doc


def prepare_sinnoh_payload(game_scratch,stage,reports,*,scene_receipt_zip=None,
                           regional_start_runtime=None,baseline_report=None):
    """Prepare exactly six map overrides and a possible additive graph in memory.

    reports is the root runner's isolated temp dir containing SR05/IB02 and,
    unless baseline_report was passed, its own current verified baseline
    receipt. No assets, saves or files are copied/written here. Dependencies
    are returned inert. Expects an already assembled 990-map game, never a
    user's live install or an SR04 stage in place of that assembled game.
    """
    game=safe_path(game_scratch)
    stage=safe_path(stage)
    reports=safe_path(reports)
    need(stage==safe_path(reports/"mapid-sinnoh-sr02/terrain") and game!=stage and
         (game.is_relative_to(reports) or
          (game.parent.name==".blue-work" and game.name=="kanto-mapid-reindexed-182")),
         "unrecognized scratch locations")
    need(not any(p.casefold()=="bluemapidlabdeployment" for p in game.parts),"actual deployment directory refused")
    checked=checked_scene_receipt(scene_receipt_zip)
    src_report=as_json(read(reports/"blue-mapid-sr05-stage.json",MAX_REPORT))
    ib=as_json(read(reports/"blue-mapid-ib02.json",MAX_REPORT))
    now=(as_json(read(reports/"physical-prologue-baseline-report.json",MAX_REPORT))
         if baseline_report is None else baseline_report)
    need(src_report["marker"]=="MAPID_SINNOH_SR04_144_TERRAINS_WITH_16_AUTHORED_STAGED_OK" and
         src_report["original_staged"]==128 and len(src_report["authored_staged"])==16 and
         src_report["stock_preserved"]==207 and src_report["campaign_events_imported"] is False and
         ib["marker"]==IB_MARKER and ib["maps_indexed"]==990 and
         now["scope"]=="source_assembly_only" and now["map_count"]==990 and
         now["active_events_installed"] is False and now["game_exe_started"] is False,
         "scratch baseline is missing the authoritative SR04, IB02 or current real-table receipt")

    related=(MAPINFO,TILESETS,*(rel(i) for i in (*IDS,*CONTROL)))
    src={key:read(stage/key) for key in related}
    fingerprint={key:src_report["file_sha256"][key] for key in related}
    need(all(hash_(src[key])==fingerprint[key] for key in related),"SR04 bytes drifted from local verification")
    reference=verify_projection(src,fingerprint,ib)
    live={key:read(game/key) for key in related}
    live_checks={MAPINFO:now["controls"]["MapInfos"],TILESETS:now["controls"]["Tilesets"]}
    idx=loads(live[MAPINFO]); tiles=loads(live[TILESETS])
    need(len(idx)==990 and all(mid in idx for mid in (*IDS,*CONTROL)),
         "actual index is not the 990-map verified baseline")
    for mid in (*IDS,*CONTROL):
        key=rel(mid)
        entry=now["maps"][key]
        m=loads(live[key])
        slot=m.attrs["@tileset_id"]
        need(0<slot<len(tiles) and slot==entry["tileset_slot"] and
             len(m.attrs["@events"])==entry["existing_events"],
             f"{key}: actual slot or authored events do not match root receipt")
        live_checks[key]=entry["sha256"]
        row=reference[mid][1].attrs
        art=[("Tilesets",row["@tileset_name"]),*(("Autotiles",n) for n in row["@autotile_names"])]
        for kind,graphic in art:
            if graphic:
                v=f"Graphics/{kind}/{graphic.decode('ascii')}.png"
                if v not in live:
                    live[v]=read(game/v)
                    live_checks[v]=ib["staged_sha256"][v]
    need(all(hash_(live[key])==live_checks[key] for key in live),
         "live controls/map/asset differ from expected staged digests")

    stock={p:read(game/p,2_000_000) for p in ART}
    sprites={}
    for key,(filename,blob,contract) in SHOT.items():
        path="Graphics/Characters/"+filename
        raw=stock[path]
        need(git_blob(raw)==blob,"stock Sinnoh character graphics drift")
        sprites[key]={"path":path,"git_blob":blob,"sha256":hash_(raw),
                      "event_contract":contract,"pose":png_pose(raw),"runtime_render_observed":False}
    auth={"geometry_fingerprints":fingerprint,"sprites":sprites}
    terrain=check_outdoor(stage,fingerprint)
    h,h_maps=home(stage,None,terrain,auth,emit=False,stock_bytes=stock)
    _,l_maps=verity(stage,None,terrain,auth,emit=False,stock_bytes=stock)
    summary,candidate,_=combine_maps(stage,terrain,h_maps,l_maps,bedroom_candidate=h["bedroom_candidate"])
    need(as_json(canonical(summary))==checked,"rebuilt callback pages differ from the certified scene")
    old_graph=read(game/GRAPH,2_000_000)
    ruby={p:read(ROOT/p,200_000) for p in SCRIPTS if p!="scripts/mapid_windows/RegionalStartRuntime.rb"}
    key="scripts/mapid_windows/RegionalStartRuntime.rb"
    ruby[key]=read(regional_start_runtime if regional_start_runtime is not None else ROOT/key,200_000)
    bundles=export_bundle(checked,candidate,old_graph,stock,ruby)
    overlays=integrated_overlay(src,fingerprint,ib,live,live_checks,candidate,checked_summary(checked))
    need(overlays.keys()=={rel(mid) for mid in IDS},"only reviewed Sinnoh maps may be returned")
    if bundles["connections"]!=old_graph:
        need(bundles["connections"].startswith(old_graph),"unrelated connections rewritten")
        overlays[GRAPH]=bundles["connections"]
    passive={k:bundles[k] for k in ("ruby_in_load_order","required_mounted_art","candidate_spawn",
                                     "game_exe_verified","provider_enabled","can_install")}
    return overlays,passive
