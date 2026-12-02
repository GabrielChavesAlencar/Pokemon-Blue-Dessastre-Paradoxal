"""Verified Unova and Kalos projection for the 990-map integration gate."""
from pathlib import Path
import re

from integrated_gate_a import sha
from integrated_gate_b import merge
from kanto_remap_audit import ROOT, need
from verify_fixture import text
from unova_lab_windows_fieldwork import IDS as U_IDS, CFG as U_CFG, EVENT_CLASSES
from unova_lab_windows_fieldwork import stage as stage_unova
from kalos_lab_windows_terrains import BLOCK as K_IDS, ART as K_ART, CFG as K_CFG
from kalos_lab_windows_terrains import stage as stage_kalos

MARKER = "MAPID_INTEGRATED_IB02_990_MAPS_ALL_SIX_STRUCTURAL_OK"
U_ART = re.compile(r"Graphics/Tilesets/BlueLab_UnovaOpening\.png\Z")
U_RUNTIME = {U_CFG, "PBS/encounters_blue_mapid_ur03.txt", "Data/blue-mapid-ur03-story.rb"}


def unova_auditor(cfg):
    doors = {(r["source"], r["event"]): r for r in cfg["doors"]}
    story = {(r["map"], r["event"]): name for name,r in cfg["fieldwork"].items()}
    need(len(doors) == 12 and len(story) == 3 and doors.keys().isdisjoint(story), "wrong Unova event manifest")

    def audit(mid, events):
        need(set(events) == {key[1] for key in doors.keys() | story.keys() if key[0] == mid},
             "unclassified Unova event")
        for eid, event in events.items():
            attrs = event.attrs
            (page,) = attrs["@pages"]
            (x,y) = attrs["@x"],attrs["@y"]
            rows = [(c.attrs["@code"], c.attrs["@parameters"]) for c in page.attrs["@list"]]
            codes = [code for code,args in rows]
            need(attrs["@id"] == eid, "Unova event ownership mismatch")
            if (mid,eid) in doors:
                d = doors[(mid,eid)]
                need(d["destination"] in U_IDS and list((x,y)) == d["threshold"] and
                     page.attrs["@trigger"] == 1, "wrong Unova warp source or destination")
                expected = [0,d["destination"],*d["arrival"],2,0]
                if codes == [201,0]:
                    need(rows[0][1] == expected, "Unova door target mismatch")
                else:
                    need((mid,d["destination"]) == (4002,4004) and codes == [111,201,411,355,412,0]
                         and rows[0][1][0] == 12 and text(rows[0][1][1]) == "BlueUnovaOpeningStory.checked_in?"
                         and rows[1][1] == expected and
                         text(rows[3][1][0]) == "BlueUnovaOpeningStory.block_route", "Unova guard changed")
            else:
                name = story[(mid,eid)]
                need(page.attrs["@trigger"] == 0 and codes == [355,0] and
                     text(rows[0][1][0]) == "BlueUnovaOpeningStory." + name,
                     "Unova story handler outside three approved calls")
    return audit


def finish(tmp, provenance, stock, base, base_pal, infos, palettes, occupied, files):
    need(provenance == (ROOT/"kalos-provenance").resolve(strict=True), "unexpected Kalos checkout")
    unova = tmp/"blue-mapid-ib02-unova"
    assets, cfg = stage_unova(stock,unova)
    up = merge(base,base_pal,infos,palettes,occupied,files,"unova",unova,
               {p:sha(raw) for p,raw in assets.items()},U_IDS,U_ART,extra_files=U_RUNTIME,
               audit_events=unova_auditor(cfg),serialization_classes=EVENT_CLASSES)
    kalos = tmp/"blue-mapid-ib02-kalos"
    verified_frlg = (ROOT/".blue-work/frlg-source/Essentials FRLG").resolve(strict=True)
    # The same FRLG archive was verified and extracted for Kanto. Kalos's
    # pinned consumer independently checks every required member's exact SHA.
    found, missing, notes, k_hashes = stage_kalos(stock,provenance,verified_frlg,kalos)
    need(found == K_IDS and not missing, "Kalos must provide all 165 exact terrains")
    kp = merge(base,base_pal,infos,palettes,occupied,files,"kalos",kalos,k_hashes,K_IDS,K_ART,
               extra_files={K_CFG})
    need(len(up)==1 and len(kp)==3 and set(up.values()).isdisjoint(kp.values()),
         "Unova/Kalos palette slots were not kept distinct")
    need(set(files) >= U_RUNTIME | {K_CFG}, "audited config files missing")
    return {"marker":MARKER,"unova":7,"kalos":165,"unova_palette_slots":up,"kalos_palette_slots":kp,
            "unova_verified_door_references":cfg["doors"],"unova_reviewed_story_events":3,
            "unova_encounter_data_in_fixture":True,"kalos_terrain_only":True,
            "inter_region_travel_enabled":False,"kalos_unresolved":notes}


if __name__=="__main__":
    raise SystemExit("Use integrated_gate_b.py on the hosted experimental runner.")
