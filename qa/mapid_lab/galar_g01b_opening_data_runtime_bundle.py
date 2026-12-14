"""Combine the nine Galar maps, regional Dex, exact stock data deltas and boot scripts.

Nothing is copied to the repository game tree or opened by Game.exe. Store
only the digest receipt externally; all native data stays in runner scratch.
"""
from hashlib import sha256,sha1
import json,os,sys
from pathlib import Path

DONOR={
  "Graphics/Characters/NPC_SWSH_Leon.png": "28c1a7c27da23f9b7ce4a81905e68ec5b6f83401",
  "Graphics/Characters/NPC_SWSH_Mom.png": "c29e4c6823cf412416dbf2c3fa94281bdf575040",
  "Graphics/Characters/Followers/WOOLOO.png": "a84305320f8b42240387b7cb2b1a2a10d86ea58f",
  "Graphics/Characters/Followers/SKWOVET.png": "1f7205c752d729604267b4d00f42afc2064086b6",
  "Graphics/Characters/Followers/ROOKIDEE.png": "d2726a94ff2872b7087e7c00f139df6d20ced863",
  "Graphics/Characters/Followers/NICKIT.png": "028b9d09b4ad613e233526a2011bd99e865ac77b",
  "Graphics/Characters/Object ball.png": "75bea291f75b6ce2ba9c03fd93cc9c060a9b9e7b",
  "Graphics/Pokemon/Front/ZACIAN.png": "42acd9b63c25041332cd7adf1462230a09099283",
  "Graphics/Pokemon/Front/ZAMAZENTA.png": "b2114270c9bfed696ee35a6d67c5abbf68c3e2aa",
  "Audio/SE/Cries/WOOLOO.ogg": "5f48e70dcbe943877eb3f9fd41f50ac975b17e21"
}
MAPS={7000:[1,2,3,7022,7210],7001:[2,7241,7243,7251],7011:[7261,7262,7263,7264,7265],
 7012:[7252,7253],7021:[1,7208],7022:[7022,7201,7202,7203,7204,7205,7206,7207,7211,7212],
 7024:[7242,7281],7025:[7254],7098:[7244,7282]}
EXPECTED_MAPS=set(MAPS)
CORE=("MapInfos.rxdata","Tilesets.rxdata","map_connections.dat","regional_dexes.dat",
      "encounters.dat","trainer_types.dat","trainers.dat")
RUNTIME_SCOPED=("GalarWealdBattleRuntime.rb","GalarWealdChapter.rb","GalarWealdNativeRecovery.rb",
 "GalarWealdOpeningPortV2.rb","Journey.rb")
CURRENT_SCOPED=("GalarOpeningBootHost.rb","GalarOpeningAssetWitness.rb","GalarOpeningLifecycleV2.rb","GalarApprovedOpening.rb","GalarFirstHopBattle.rb",
 "GalarSoniaDexSaveGuard.rb","GalarRoute1CohortSeal.rb","GalarRoute1CandidateBoot.rb","GalarRoute1EncounterSource.rb","GalarRoute1FieldSheetBinding.rb",
 "GalarRoute1SpriteHost.rb","GalarRoute1VisibleActors.rb","GalarRoute1VisiblePopulation.rb",
 "GalarRoute1VisibleBattle.rb","GalarRoute1VisibleRuntime.rb","GalarRoute1EncounterNativeBinding.rb","GalarRoute1InstallBoundary.rb")
ROUTE1_MIRROR=("GalarRoute01NativePages.rb","GalarRoute01Pickups.rb","GalarRoute01PostWealdSourceGate.rb")
ROUTE1_ORDER=("GalarRoute1EncounterSource.rb","GalarRoute1FieldSheetBinding.rb","GalarRoute1SpriteHost.rb",
 "GalarRoute1VisibleActors.rb","GalarRoute1VisiblePopulation.rb","GalarRoute1VisibleBattle.rb",
 "GalarRoute1VisibleRuntime.rb","GalarRoute1EncounterNativeBinding.rb","GalarRoute1InstallBoundary.rb")+ROUTE1_MIRROR

def need(ok,e):
    if not ok:raise ValueError(e)

def sha(d):return sha256(d).hexdigest()
def blob(d):return sha1(b"blob "+str(len(d)).encode()+b"\0"+d).hexdigest()
def raw(p):
    need(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=16*1024*1024,"not a bounded plain input "+p.name)
    return p.read_bytes()

def stage(nine,hop,catalog,weald,chapter,donor,old_port,mirror,out):
    root=Path(__file__).resolve().parents[2]
    need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and
         out.parent.is_dir() and not out.resolve().is_relative_to(root),"fresh hosted scratch only")
    n,h,e,w,b=[json.loads(raw(x/"receipt.json")) for x in (nine,hop,catalog,weald,chapter)]
    source=nine/"cohort"
    six=json.loads(raw(source/"receipt.json"))
    initial={k:int(v["id"]) for k,v in six["maps"].items()}
    need(set(n["maps"])==EXPECTED_MAPS and n["native"] is False and n["runtime_attached"] is False and
      n["new_game_enabled"] is False and n["wedgehurst_six_protected"] is True and
      set(initial.values())=={7001,7011,7012,7024,7025,7098},"not the signed nine-map source")
    need(set(n["overlay"]["maps"])=={"7000","7021","7022"} and
      all(n["overlay"]["events"][k]==MAPS[int(k)] for k in n["overlay"]["events"]),"signed Weald event inventory differs")
    need(h["existing_rows_changed"]==0 and h["trainer_actual_gameplay"] is False and
      h["catalogs"]["trainer_types.dat"]["added_rows"]==1 and h["catalogs"]["trainers.dat"]["added_rows"]==3,
      "wrong isolated Hop catalogue")
    need(e["map"]==7011 and (e["added_rows"],e["changed_original_rows"],e["stock_land"])==(1,0,21)
      and e["candidate"]==b["encounter_catalog_sha"] and six["maps"]["r01"]["sha256"]==b["expected_map_sha"],
      "Route 1 table no longer belongs to this opening")
    need(set(w["files"])==set(RUNTIME_SCOPED) and w["native"] is False and w["bound_live"] is False and
      b["native"] is False and b["installer"] is False and
      b["wedgehurst_manifest_sha"]==sha(raw(source/"receipt.json")),"wrong runtime or binding cohort")
    out.mkdir()
    target=out/"windows-layout"
    target.mkdir()
    pins={}
    def put(label,body,sealed=None,resource=True):
        checksum=sha(body)
        need(sealed is None or checksum==sealed,"data digest changed for "+label)
        p=target/label
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:f.write(body)
        if resource:pins[label]=checksum
        return checksum
    for m in sorted(EXPECTED_MAPS):
        p=f"Data/Map{m}.rxdata"
        expected=n["overlay"]["maps"][str(m)] if m in (7000,7021,7022) else next(v["sha256"] for v in six["maps"].values() if v["id"]==m)
        put(p,raw(source/p),expected)
    for name in CORE:
        p="Data/"+name
        if name in h["catalogs"]:
            put(p,raw(hop/name),h["catalogs"][name]["sha256"])
        elif name=="encounters.dat":
            put(p,raw(catalog/name),e["candidate"])
        else:
            put(p,raw(source/p))
    roles=sorted((source/"Graphics/Tilesets").glob("*.png"))
    need(len(roles)==9,"opening missing exact nine role atlases")
    for p in roles:put("Graphics/Tilesets/"+p.name,raw(p))
    for label,git in DONOR.items():
        content=raw(donor/label)
        need(blob(content)==git,"wrong pinned original cast resource "+label)
        put(label,content)
    for label in ("Graphics/Characters/trainer_BLUE_GALAR_HOP_QA.png","Graphics/Trainers/BLUE_GALAR_HOP_QA.png"):
        put(label,raw(source/label))
    sonia=source/"raw-chapter/base_opening/trainer_BLUE_GALAR_SONIA_QA.png"
    put("Graphics/Characters/trainer_BLUE_GALAR_SONIA_QA.png",raw(sonia))
    package="Runtime/"
    script_hash={}
    for label in RUNTIME_SCOPED:
        script_hash[label]=put(package+label,raw(weald/label),w["files"][label],resource=False)
    for label in CURRENT_SCOPED:
        script_hash[label]=put(package+label,raw(root/"scripts/regions"/label),resource=False)
    mirror_bytes=raw(mirror/"receipt.json")
    mirror_proof=json.loads(mirror_bytes)
    map7011=pins["Data/Map7011.rxdata"]
    def hex64(s):return isinstance(s,str) and len(s)==64 and all(x in "0123456789abcdef" for x in s)
    need(mirror_proof["map"]==7011 and mirror_proof["map_sha256"]==map7011 and
      mirror_proof["event_ids"]==MAPS[7011] and set(mirror_proof["files"])==set(ROUTE1_MIRROR) and
      mirror_proof["mirrors_only_changed_flags"] is True and mirror_proof["lifecycle_gate_required"] is True and
      mirror_proof["native"] is False and mirror_proof["installer"] is False and
      hex64(mirror_proof["binding_sha256"]) and all(hex64(v) for v in mirror_proof["files"].values()),
      "mirror does not match the exact five-page Route 1 candidate")
    for label in ROUTE1_MIRROR:
        source_bytes=raw(mirror/label)
        if label=="GalarRoute01Pickups.rb":
            pinmap=f'REVISION_PINS = {{"{map7011}"=>"{mirror_proof["binding_sha256"]}"}}.freeze'.encode()
            need(source_bytes.count(pinmap)==1,"unbound or incorrectly pinned Route 1 pickup source")
        script_hash[label]=put(package+label,source_bytes,mirror_proof["files"][label],resource=False)
    need(all(label in script_hash for label in ROUTE1_ORDER),"Route 1 runtime dependencies are incomplete")
    put(package+"route1_generated_pages_receipt.json",mirror_bytes,resource=False)
    route_part={"schema":"blue-galar-route1-window-source-cohort-v2","map_id":7011,
      "map_sha256":map7011,"encounter_data_sha256":pins["Data/encounters.dat"],
      "event_ids":MAPS[7011],"grass":b["route1_grass"],"generated_binding_sha256":mirror_proof["binding_sha256"],
      "generated_receipt_sha256":sha(mirror_bytes),"scripts":{k:script_hash[k] for k in ROUTE1_ORDER},
      "candidate_load_order":list(ROUTE1_ORDER),"executable_activation":False,"native":False}
    route_bytes=(json.dumps(route_part,sort_keys=True,separators=(",",":"))+"\n").encode()
    (out/"opening_route1_boot_candidate.json").write_bytes(route_bytes)
    put(package+"opening_route1_boot_candidate.json",route_bytes,resource=False)
    for label,pin in (("GalarWedgehurstChapter.rb","signed_chapter_code_sha"),
                  ("GalarWedgehurstPreviewBinding.rb","activation_code_sha")):
        script_hash[label]=put(package+label,raw(chapter/label),b[pin],resource=False)
    door=raw(old_port/"scripts/regions/GalarWealdDoor.rb")
    need(blob(door)=="bbd3a4c1e653aeb87661f25a191126a8b831147e","unexpected native Weald door source")
    script_hash["GalarWealdDoor.rb"]=put(package+"GalarWealdDoor.rb",door,resource=False)
    chapter_pin=put(package+"wedgehurst_manifest.json",raw(chapter/"wedgehurst_manifest.json"),
       b["wedgehurst_manifest_sha"],resource=False)
    manifest={"schema":"blue-galar-opening-qa-v2","files":pins,"maps":MAPS,"spawn":[7021,7,7]}
    packed=(json.dumps(manifest,sort_keys=True,ensure_ascii=False,separators=(",",":"))+"\n").encode()
    need(len(packed)<32768 and len(pins)<=64 and sum((target/p).stat().st_size for p in pins)<48*1024*1024,
       "opening bundle exceeds the signed loader limits")
    (out/"opening_manifest_candidate.json").write_bytes(packed)
    proof={"maps":sorted(EXPECTED_MAPS),"runtime_scripts":script_hash,
      "manifest_candidate_sha256":sha(packed),"wedgehurst_data_sha256":chapter_pin,"hashed_resources":len(pins),
      "route1_boot_candidate_sha256":sha(route_bytes),"route1_generated_pages_sha256":sha(mirror_bytes),
      "route1_script_count":len(ROUTE1_ORDER),"route1_page_count":len(MAPS[7011]),
      "trainer_rows_added":3,"wild_rows_added":1,"preserved_previous_stock_records":True,
      "lifecycle_callback_loaded":False,"natural_producers_loaded":False,"new_game_enabled":False,
      "native":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(proof,sort_keys=True)+"\n",encoding="utf8")
    print(f"MAPID_GALAR_G01B_OPENING_DATA_RUNTIME_BUNDLE_OK maps=9 resources={len(pins)} trainers=3 encounters=1 native=false installer=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
