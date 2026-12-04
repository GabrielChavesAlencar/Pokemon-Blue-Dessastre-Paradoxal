"""Read-only Sinnoh handoff verification and additive candidate graph merge."""
from hashlib import sha1,sha256
import json
from pathlib import Path
import sys

MAPS=(3000,3001,3002,3003,3005,3009)
R201=3004
SPAWN=(3000,9,8,2)
EDGES=((3002,"N",2,3004,"S",0),(3009,"E",0,3004,"W",4))
ART={
 "Graphics/Characters/NPC_DPP_Johanna.png":"8cf09e23ec5bdc151597ea6fac03e846fabf77b9",
 "Graphics/Characters/NPC_DPP_Barry.png":"6d1bdb1f0a1fa932ceb738056c52a2eb5ab837fd",
 "Graphics/Characters/NPC_DPP_Rowan.png":"c001e01eaf438ee61a15c8acb4f8ed5af6095946",
 "Graphics/Characters/Object ball.png":"75bea291f75b6ce2ba9c03fd93cc9c060a9b9e7b",
}
SCRIPTS={
 "scripts/mapid_windows/RegionalStartRuntime.rb":"a23d13305670fe2b8e02441e143ebf4a62a2047a",
 "scripts/regions/SinnohPilot.rb":"507471cb2e71e8fa5204c64eb3d7f167e9edae31",
 "qa/mapid_lab/sinnoh_physical_prologue_combined.rb":"c7d173961dae2f1cf334608846dc39fa579b1ec4",
}
DIRECTIONS={"N":"N","S":"S","E":"E","W":"W","North":"N","South":"S","East":"E","West":"W"}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def blob(data):
    need(type(data) is bytes and len(data)>0,"expected original bytes")
    return sha1(f"blob {len(data)}\0".encode("ascii")+data).hexdigest()


def checked_summary(summary):
    need(summary["marker"]=="MAPID_SINNOH_PHYSICAL_PROLOGUE_COMBINED_QA_ONLY" and
         tuple(summary["maps_touched"])==MAPS and tuple(summary["start_candidate"])==SPAWN and
         tuple(map(tuple,summary["connections_candidates"]))==EDGES and
         summary["untouched_terrain_link"]==R201 and summary["terrain_unchanged"] is True and
         summary["action_triggers"]==6 and summary["touch_triggers"]==10 and
         summary["install_approval"] is False and summary["grant_provider"] is False and
         summary["native_events_verified"]==summary["client_files_written"]==summary["saves_touched"]==0,
         "not the exact detached 16-event acceptance receipt")
    digest={f"Data/Map{int(k)}.rxdata":v for k,v in summary["overlay_hashes"].items()}
    need(digest.keys()=={f"Data/Map{i}.rxdata" for i in MAPS} and
         all(len(h)==64 and set(h)<=set("0123456789abcdef") for h in digest.values()),"unexpected overlay hash list")
    return digest


def reverse(a):
    return a[3:]+a[:3]


def endpoints(a):
    return {(a[0],a[1]),(a[3],a[4])}


def parse(data):
    need(type(data) is bytes and b"\x00" not in data and len(data)<2_000_000,"bad PBS geometry")
    for raw in data.decode("utf-8-sig").splitlines():
        line=raw.split("#",1)[0].strip()
        if not line:
            continue
        fields=[s.strip() for s in line.split(",")]
        need(len(fields)==6 and fields[1] in DIRECTIONS and fields[4] in DIRECTIONS,
             "unrecognized existing map connection; preserve bytes, merge refused")
        yield (int(fields[0]),DIRECTIONS[fields[1]],int(fields[2]),int(fields[3]),DIRECTIONS[fields[4]],int(fields[5]))


def add_connections(existing):
    rows=list(parse(existing))
    pending=[]
    forbidden={frozenset((i,3005)) for i in (3002,3004,3009)}
    need(not any(frozenset((x[0],x[3])) in forbidden for x in rows),
         "legacy/direct Verity shortcut conflicts; merge refused")
    for edge in EDGES:
        match=[x for x in rows if x in (edge,reverse(edge))]
        need(len(match)<=1,"existing exact Sinnoh seam duplicated")
        need(not any(endpoints(x)&endpoints(edge) and x not in match for x in rows),
             "existing Sinnoh edge already in use; merge refused")
        if not match:
            pending.append(edge)
    if not pending:
        return existing
    nl=b"\r\n" if b"\r\n" in existing else b"\n"
    joiner=nl if existing and not existing.endswith(b"\n") else b""
    return existing+joiner+nl.join(",".join(str(x) for x in edge).encode("ascii") for edge in pending)+nl


def export_bundle(summary, overlays, current_connections, mounted_art, ruby_sources):
    """Verify actual bytes, return proposed scratch overrides only. No mounts.

    mounted_art is the authenticated caller's stock sprites from pinned Decades;
    never copy these into an output bundle. ruby_sources maps the exact three
    SCRIPTS repository names in load order. Any drift rejects the full bundle.
    """
    expected=checked_summary(summary)
    need(overlays.keys()==expected.keys() and all(type(overlays[k]) is bytes and
         sha256(overlays[k]).hexdigest()==digest for k,digest in expected.items()),
         "overlay does not match real six-map receipt")
    need(set(ART)<=set(mounted_art) and all(blob(mounted_art[k])==v for k,v in ART.items()),
         "installed stock character PNG differs; do not substitute or copy assets")
    need(ruby_sources.keys()==SCRIPTS.keys() and all(blob(ruby_sources[k])==v for k,v in SCRIPTS.items()),
         "runtime source differs from pin")
    return {"rpg_data":dict(overlays),
            "connections":add_connections(current_connections),
            "ruby_in_load_order":[(key,ruby_sources[key]) for key in SCRIPTS],
            "required_mounted_art":list(ART),"candidate_spawn":SPAWN,
            "game_exe_verified":False,"provider_enabled":False,"can_install":False}


def audit_report_and_connections(report_path):
    with Path(report_path).open(encoding="utf-8") as f:
        s=json.load(f)
    checked_summary(s)
    one=b"# Test unowned baseline\r\n276,E,2,348,W,0\r\n"
    added=add_connections(one)
    need(added.startswith(one) and tuple(parse(added))[1:]==EDGES,"union not additive")
    need(add_connections(added)==added,"reopening would add duplicates")
    reverse_existing=b"# do not reorder\n3004,South,0,3002,North,2\n"
    need(add_connections(reverse_existing).startswith(reverse_existing),"equivalent reverse edge rewritten")
    for bad in (b"3002,N,8,3004,S,0\n", b"3004,W,4,3005,E,46\n", b"3002,N,2,3004,S,0\n3004,S,0,3002,N,2\n"):
        try:
            add_connections(bad)
        except ValueError:
            continue
        raise ValueError("bad merge accepted")
    print("MAPID_SINNOH_DETACHED_EXPORT_CONTRACT_OK owned_maps=6 appended_connections=2 protected_controls=3 approved_for_install=0")


if __name__=="__main__":
    audit_report_and_connections(sys.argv[1])
