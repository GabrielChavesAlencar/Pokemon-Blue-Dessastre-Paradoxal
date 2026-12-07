"""Detached preflight for the exact Unova 4078 addition to the MapID 991 world."""
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from source_inventory import ROOT, git_blob, loads, require
from qa.mapid_lab import registry
from mapid_bianca_source_join import BUNDLE, HOUSE, INDEX, OPENING, ROUTE2, TILESETS, TOWN, manifest_for

ELM = 1074
DECADES_AGENT = 9077
HOME_KEY = "unova:bw:bianca_house"
EVIDENCE = "unova:bianca:source_992:47817884370"
# Full authenticated 990 physical world + Bianca; independently excludes Elm.
SOURCE_990_AND_HOUSE_KEYS_SHA256 = "c4be4dea029fe733754c58094e7db58733b18018bfc277cdb9246af132a99f06"
TRAVEL_CALL = b"BlueMapIDRegionalPrologue.exact_world?(index)"
LEGACY_CALL = b"index.is_a?(Hash) && index.size == 990"
OLD_GUARD = b"    idx.is_a?(Hash) && idx.size == 991 && idx.keys.sort == IDS"
EXACT_GUARD = (b"    idx.is_a?(Hash) && idx.size == IDS.length && "
               b"idx.keys.all? { |id| id.is_a?(Integer) } && idx.keys.sort == IDS")
IDS_LINE = re.compile(rb"(?m)^  IDS = (\[[0-9, ]+\])\.freeze$")
MODULE = b"module BlueMapIDRegionalPrologue\n"
PRIOR = (4000,4001,4002,4003,4004,4005,4006)
NAMES = ("lab_johto_points","lab_hoenn_points","sinnoh_points","unova_points","kalos_points")


def expected_world(before, after):
    old = manifest_for(before)
    new = manifest_for(after)
    b,a = set(old["expected_ids"]),set(new["expected_ids"])
    require(old["expected_count"]==991 and new["expected_count"]==992
            and a-b=={HOUSE} and b<=a and set(PRIOR)|{ELM,DECADES_AGENT}<=b
            and ROUTE2 not in a, "world change is not precisely 991 plus 4078")
    require(manifest_for(a-{ELM})["keys_sha256"]==SOURCE_990_AND_HOUSE_KEYS_SHA256,
            "world fingerprint is not the authenticated MapID world")
    return new


def reserve_bianca(base):
    taken = registry.validate(base)
    require(HOME_KEY not in base["maps"] and HOUSE not in taken
            and str(HOUSE) not in base["quarantine"]
            and {row["id"] for row in base["maps"].values() if row["owner"]=="unova"}==set(range(4000,4078))
            and base["maps"]["unova:bw:route_02"]["state"]=="reserved", "Unova ledger drift or 4078 collision")
    out = deepcopy(base)
    require(registry.reserve(out,HOME_KEY,EVIDENCE)==HOUSE, "registry allocator would use another ID")
    registry.audit_transition(base,out)
    require({k:v for k,v in out["maps"].items() if k!=HOME_KEY}==base["maps"]
            and out["quarantine"]==base["quarantine"], "unrelated registry data changed")
    return out


def rebind_provider(start, travel, before, after):
    """Return only updated RegionStart bytes. Caller still owns installation and launch policy."""
    plan = expected_world(before,after)
    require(start.count(MODULE)==1 and travel.count(TRAVEL_CALL)==5 and LEGACY_CALL not in travel,
            "regional provider/callsite inventory differs")
    body = start[start.index(MODULE):]
    lines = list(IDS_LINE.finditer(body))
    require(len(lines)==1 and body.count(b"  def self.exact_world?(idx)\n")==1 and
            body.count(OLD_GUARD)==1 and body.count(b'def self.verified_spawn(region)')==1,
            "old provider format or predicate differs")
    current = tuple(json.loads(lines[0][1]))
    require(current == manifest_for(before)["expected_ids"], "old provider did not bind the exact 991 ledger")
    require(all(len(re.findall(rb"(?m)^  def self\."+name.encode()+rb"\b",travel))==1 for name in NAMES),
            "unexpected regional method inventory")
    new_ids = repr(list(plan["expected_ids"])).encode("ascii")
    rhs = b"  IDS = "+new_ids+b".freeze"
    span = lines[0].span()
    changed = body[:span[0]]+rhs+body[span[1]:]
    changed = changed.replace(OLD_GUARD,EXACT_GUARD,1)
    updated = start[:-len(body)]+changed
    # Byte-for-byte recovery proves the guard and ID array were the only two changes.
    require(updated.replace(EXACT_GUARD,OLD_GUARD,1).replace(rhs,lines[0][0],1)==start,
            "provider changed beyond explicitly owned ledger bindings")
    return updated,plan


def event_inventory(world):
    events = world.attrs["@events"]
    edges = []
    for number,event in events.items():
        ep = event.attrs
        for page_number,page in enumerate(ep["@pages"]):
            for cmd in page.attrs["@list"]:
                if cmd.attrs["@code"]==201:
                    op = cmd.attrs["@parameters"]
                    require(len(op)==6 and op[0]==0 and page.attrs["@trigger"]==1,"unexpected opening event")
                    edges.append((number,page_number,ep["@x"],ep["@y"],*op))
    return sorted(edges)


def prove_existing(source,scratch,provider_source):
    """Invite no device/compiler; 990 real terrain plus a policy-only Elm record stand-in."""
    root = source.resolve(strict=True)
    idx0 = loads((root/INDEX).read_bytes())
    dir_out = scratch/"unova-mapid-4078-detached"
    delta = {rel:(dir_out/rel).read_bytes() for rel in BUNDLE}
    idx1 = loads(delta[INDEX])
    require(len(idx0)==990 and len(idx1)==991 and ELM not in idx0 and ELM not in idx1,
            "expected existing read-only pre-Elm world and verified home layer")
    old_ids,new_ids = set(idx0)|{ELM},set(idx1)|{ELM}
    old_maps = {i:loads((root/f"Data/Map{i}.rxdata").read_bytes()) for i in PRIOR}
    old_edges = {i:event_inventory(m) for i,m in old_maps.items()}
    require(sum(map(len,old_edges.values()))==12, "unexpected old Unova transfer inventory")
    new_town = loads(delta[TOWN])
    old_town = old_maps[4002]
    require(all(new_town.attrs["@events"][k]==v for k,v in old_town.attrs["@events"].items())
            and set(event_inventory(old_town)) < set(event_inventory(new_town))
            and len(event_inventory(new_town))==len(event_inventory(old_town))+1
            and len(event_inventory(loads(delta[f"Data/Map{HOUSE}.rxdata"])))==1,
            "pre-existing Unova doors changed")
    prior_digest = sha256((root/f"Data/Map{DECADES_AGENT}.rxdata").read_bytes()).hexdigest()
    # Exact renderer source is pinned by the parent commit. Read its predicate/body,
    # derive this test provider text from that verbatim Ruby template, and do not
    # instantiate/mutate a user profile or call the Android/Windows factory.
    renderer = provider_source.read_bytes()
    require(git_blob(renderer)=="373988ced495af69cf460f0d71333f803e2c4f51", "production provider source pin differs")
    fn, = [n for n in ast.parse(renderer).body if isinstance(n,ast.FunctionDef)
           and n.name=="append_verified_provider"]
    template, = [n.value for n in fn.body if isinstance(n,ast.Assign)
                 and any(isinstance(target,ast.Name) and target.id=="provider" for target in n.targets)]
    require(isinstance(template,ast.BinOp) and isinstance(template.op,ast.Mod)
            and isinstance(template.left,ast.Constant) and type(template.left.value) is str,
            "unreviewed provider template")
    decoded = template.left.value.encode("utf-8").lstrip(b"\n")
    require(decoded.startswith(MODULE) and decoded.count(b"\nend\nunless")==1, "reviewed provider block missing")
    start = decoded.split(b"\nend\nunless",1)[0]+b"\nend\n"
    raw_ids = repr(sorted(old_ids)).encode("ascii")
    spawn_map = b'{"JOHTO"=>[1002,13,34,2].freeze,"HOENN"=>[2004,25,6,2].freeze,"SINNOH"=>[3000,9,8,2].freeze}'
    ready = (b'    return nil unless exact_world?(load_data("Data/MapInfos.rxdata"))\n'
             b'    return nil if region == "HOENN" && !(defined?(BlueMapIDHoennPhysicalRelease) && BlueMapIDHoennPhysicalRelease.ready?)\n')
    start = start % (raw_ids,spawn_map,ready)
    travel = (ROOT/"scripts/mapid_windows/JohtoTravel.rb").read_bytes()
    require(travel.count(LEGACY_CALL)==5,"source overlay does not have five original guards")
    travel = travel.replace(LEGACY_CALL,TRAVEL_CALL)
    proposed,plan = rebind_provider(start,travel,old_ids,new_ids)
    require(start!=proposed and old_ids|{HOUSE}==new_ids, "provider delta absent")
    base_registry=registry.parse((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())
    new_registry=reserve_bianca(base_registry)
    quarantined=deepcopy(base_registry)
    quarantined["quarantine"][str(HOUSE)]="unova:bianca:quarantine_test"
    for occupied in (new_registry,quarantined):
        try:
            reserve_bianca(occupied)
        except ValueError:
            continue
        raise ValueError("occupied or quarantined 4078 accepted")
    require(prior_digest=="4b77e80d5fcb8842e108952949701f9c080205be3e477d8aaa10c19cd8d6270c",
            "Decades 9077 source changed since lower join")
    wrong=list(new_ids-{9077}|{8999})
    invalid=(old_ids-{ELM}|{1075},new_ids-{ELM}|{1075},new_ids-{4000}|{4047},new_ids-{9077}|{8999})
    for hints in invalid:
        try:
            expected_world(old_ids,hints)
        except ValueError:
            continue
        raise ValueError("mismatched profile was accepted")
    sizes,names={},{}
    anchors={1000,1002,2000,3002,4002,*range(5000,5011)}
    for mid in anchors:
        names[mid]=idx0[mid].attrs["@name"].decode("utf-8")
        attrs=loads((root/f"Data/Map{mid}.rxdata").read_bytes()).attrs
        sizes[mid]=[attrs["@width"],attrs["@height"]]
    kalos_overlay=root/"Data/blue-mapid-ib04k-overlay"
    kl_edges=[]
    for n in range(5000,5011):
        world=loads((kalos_overlay/f"Map{n}.rxdata").read_bytes())
        for ev in world.attrs["@events"].values():
            for page in ev.attrs["@pages"]:
                for c in page.attrs["@list"]:
                    if c.attrs["@code"]==201 and c.attrs["@parameters"][:2]==[0,5002]:
                        kl_edges.append(c.attrs["@parameters"])
    require(kl_edges, "exact Kalos source has no actual landing thresholds")
    with TemporaryDirectory(dir=scratch) as t:
        tmp=Path(t)
        for name,body in (("old.rb",start),("new.rb",proposed),("travel.rb",travel)):
            (tmp/name).write_bytes(body)
        with (tmp/"keys.json").open("x",encoding="utf-8") as out:
            json.dump({"now":sorted(new_ids),"old":sorted(old_ids),"wrong":wrong,"sizes":sizes,"name":names,"kalos_edges":kl_edges},out)
        harness=Path(__file__).with_name("mapid_bianca_profile_probe.rb")
        subprocess.run(["ruby",str(harness),str(tmp)],check=True,timeout=30)
    return {"exact_guard_sha256":plan["keys_sha256"],"provider_edits":2,"travel_sites":5,
            "base_maps":990,"old_keys_with_elm":991,"new_keys_with_elm":992,"elm_id_retained":ELM,
            "elm_runtime_tested":False,"decades_9077_sha256":prior_digest,"unova_prior_doors":12,
            "unova_scene_or_route2_enabled":False,"registry_new_record":new_registry["maps"][HOME_KEY],
            "ruby_with_engine_stubs":True,"compiled":False,"native":False,"published":False}
