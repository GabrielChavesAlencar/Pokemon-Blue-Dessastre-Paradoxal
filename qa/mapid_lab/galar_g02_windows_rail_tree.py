"""Write the assembled Windows rail test tree, without starting the executable."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from galar_g02_rail_cohort import raw
from galar_g02_signed_rail_city import packed,rebind_wedge_pin
import galar_g02_wedgehurst_lab_stage as lab

RUNTIME=("GalarFirstRailJourney.rb","GalarFirstRailPort.rb","GalarStationLeonHost.rb",
         "GalarRailCohortWitness.rb","GalarRailRuntimeBinding.rb","GalarRailScratchBoot.rb")
CITY="Data/Map7001.rxdata"
TILES="Data/Tilesets.rxdata"
LIFE="GalarOpeningLifecycleV2.rb"

def sumof(data):return sha256(data).hexdigest()

def stage(opening,rail,world,out):
    tmp=Path(os.environ.get("RUNNER_TEMP","/")).resolve()
    lab.need(os.environ.get("GITHUB_ACTIONS")=="true" and not out.exists() and not out.is_symlink() and
      out.parent.resolve()==tmp and not out.resolve().is_relative_to(lab.gon.ROOT),"fresh Windows candidate tree only")
    root=opening/"windows-layout"
    old_manifest=raw(opening/"opening_manifest_candidate.json")
    old_receipt=json.loads(raw(opening/"receipt.json"))
    manifest=json.loads(old_manifest)
    cohort=raw(rail/"receipt.json")
    rail_proof=json.loads(cohort)
    world_bytes=raw(world)
    final=json.loads(world_bytes)
    lab.need(sumof(old_manifest)==old_receipt["manifest_candidate_sha256"]==final["opening_sha256"] and
      sumof(cohort)==final["rail_cohort_receipt_sha256"] and
      final["rail_journey_digest"]==rail_proof["journey_digest"] and final["reviewed_maps"]==12 and
      final["guarded_rail_transfers"]==6 and not (final["mounted"] or final["native"] or final["installer"]) and
      final["stock_inventory_audit_still_required"] is True,"combined scratch world audit not paired")
    lab.need(manifest["schema"]=="blue-galar-opening-qa-v2" and len(manifest["maps"])==9 and
      manifest["maps"]["7001"]==[2,7241,7243,7251] and old_receipt["new_game_enabled"] is False,
      "not the exact unopened nine-map opening")
    files={}
    def keep(path,body,expected=None):
        lab.need(not path.startswith("/") and all(n not in ("",".","..") for n in path.split("/")) and
          (expected is None or sumof(body)==expected),"wrong scratch bytes "+path)
        files[path]=body
    for path,h in manifest["files"].items():keep(path,raw(root/path),h)
    for label,h in old_receipt["runtime_scripts"].items():
        keep("Runtime/"+label,raw(root/"Runtime"/label),h)
    for label,h in (("wedgehurst_manifest.json","wedgehurst_data_sha256"),
                    ("opening_route1_boot_candidate.json","route1_boot_candidate_sha256"),
                    ("route1_generated_pages_receipt.json","route1_generated_pages_sha256")):
        keep("Runtime/"+label,raw(root/"Runtime"/label),old_receipt[h])
    for rel,h in rail_proof["files"].items():keep(rel,raw(rail/rel),h)
    # Nine opening roles keep that contract, but use the rebased city and
    # whole combined tileset/index. The rail peer files remain separate.
    for rel in (CITY,TILES,"Data/MapInfos.rxdata"):manifest["files"][rel]=sumof(files[rel])
    manifest["maps"]["7001"]=[2,7241,7243,7251,7300]
    raw_wedge=files["Runtime/wedgehurst_manifest.json"]
    rebased_wedge=files["Runtime/wedgehurst-rail-manifest.candidate.json"]
    first_wedge=json.loads(raw_wedge)
    final_wedge=json.loads(rebased_wedge)
    first_pin=first_wedge["chapter_readiness_digest"]
    final_pin=final_wedge["chapter_readiness_digest"]
    late=json.loads(files["Runtime/station-leon-late-page-receipt.json"])
    lab.need(first_pin!=final_pin and rebind_wedge_pin(first_wedge)==first_pin and
      rebind_wedge_pin(final_wedge)==final_pin==late["readiness_digest"],
      "rail-ready Wedgehurst owner or map digests do not match")
    chapter="GalarWedgehurstChapter.rb"
    chapter_path="Runtime/"+chapter
    pinned_line=lambda pin:f'  REVISIONS = {{"{pin}"=>true}}.freeze'.encode()
    source=files[chapter_path]
    lab.need(source.count(pinned_line(first_pin))==1 and source.count(final_pin.encode())==0,
      "opening chapter is not pinned to the original exact Wedgehurst manifest")
    files[chapter_path]=source.replace(pinned_line(first_pin),pinned_line(final_pin),1)
    files["Runtime/wedgehurst_manifest.json"]=rebased_wedge
    raw_life=files["Runtime/"+LIFE]
    old=b"7001=>[2,7241,7243,7251]"
    lab.need(raw_life.count(old)==1,"ambiguous isolated Wedgehurst event contract")
    # Render a copy in runner scratch; repository source stays inactive.
    files["Runtime/"+LIFE]=raw_life.replace(old,b"7001=>[2,7241,7243,7251,7300]",1)
    remade=packed(manifest)+b"\n"
    receipt=deepcopy(old_receipt)
    receipt["manifest_candidate_sha256"]=sumof(remade)
    receipt["wedgehurst_data_sha256"]=sumof(files["Runtime/wedgehurst_manifest.json"])
    receipt["runtime_scripts"][LIFE]=sumof(files["Runtime/"+LIFE])
    receipt["runtime_scripts"][chapter]=sumof(files[chapter_path])
    keep("Runtime/opening-manifest-with-rail.json",remade)
    keep("Runtime/opening-receipt-with-rail.json",packed(receipt)+b"\n")
    keep("Runtime/rail-cohort-receipt.json",cohort)
    keep("Runtime/rail-world-audit.json",world_bytes)
    pins={}
    for name in RUNTIME:
        r=raw(lab.gon.ROOT/"scripts/regions"/name)
        keep("Runtime/"+name,r)
        pins[name]=sumof(r)
    lab.need(b"  PINS={}.freeze" in files["Runtime/GalarFirstRailJourney.rb"],
             "repository rail runtime must remain unarmed")
    proof={"schema":"mapid-galar-g02-windows-rail-assembled-v1","nine_map_opening_sha256":sumof(remade),
      "unchanged_route1_sha256":old_receipt["route1_boot_candidate_sha256"],
      "old_opening_sha256":sumof(old_manifest),"combined_audit_sha256":sumof(world_bytes),
      "chapter_readiness_pin_rebased":True,
      "rail_hooks":pins,"files":{k:sumof(v) for k,v in sorted(files.items())},
      "protected_stock_audit_needed":True,"launcher_linked":False,"native":False,"installer":False,"mounted":False}
    out.mkdir()
    for rel,b in files.items():
        target=out/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(b)
    (out/"receipt.json").write_bytes(packed(proof)+b"\n")
    print("MAPID_GALAR_G02_WINDOWS_RAIL_TREE_ASSEMBLED_OK opening=9 railway=4 total_maps=12 native=false mounted=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
