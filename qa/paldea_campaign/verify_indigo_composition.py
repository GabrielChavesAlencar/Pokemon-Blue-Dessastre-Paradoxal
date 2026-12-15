"""Does not launch, install, or output engine files. Only checks pinned MapID composition."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path,PurePosixPath
import re
import struct
from zipfile import ZipFile

from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT,loads,serialize
from stage_approved_opening_art import require
from stage_approved_indigo_zero_entry import route

PINS={
  "surf_prior": [16921589675,"1a4410545eb7a82a58f5d1087ceb1dd5c33b7e69c3847432e78801132c71d5a4"],
  "base": [
    16919010402,
    "7b94ae7c20dada4d3a0b303a480b24ba5a8c0f98c2662903770bcf1b5f00fa5e"
  ],
  "area": [
    16877468164,
    "358759ab4c997ec3dfcf5f86f38be0a36806bc873510a8028ad992f35547568e"
  ],
  "entry": [
    16920594817,
    "70c8ce239451f98c9998a5016dd7cf87559a321dc90584d96d0557a7d890eca8"
  ],
  "chamber": [
    16923391077,
    "ab3ce2410df66f817ca130105abaf13a63052cec1e95bbf51234ec6a3c017f8e"
  ],
  "shelf": [
    16923392547,
    "928e4ff32ad0fa028c14b4cff48bdef6040fdd3737c136d21c02ca7c203c767d"
  ],
  "coastal": [
    16924695068,
    "b85b6230edfadf9f12c7d99bf61b3d8642807a24678305ef19128c9796048791"
  ],
  "swim": [
    16924640152,
    "d3c6ad73edf4635303482036b311a98006a2a3c8a5c75179b0c35df3f65a8068"
  ],
  "court": [
    16921629664,
    "5fc6a589b5854869e4a706c32c6431ed4e9694191e62585da0b2685a6c92c2e4"
  ],
  "lacey": [
    16923317722,
    "aca064464a639cf5edaa8d20a8afbddd38ddc84399247ed72b918c829ca56da6"
  ],
  "walk": [
    16921594742,
    "0b823f35b5f8edcde5d6a11dae22cc655d89db43b35274f05418e4b315e20475"
  ],
  "savanna": [
    16921599647,
    "297817e58a4d8c2d4ac0859451798fab06d33410d2600facdae5d6d8f1f71241"
  ],
  "canyon": [
    16921449696,
    "bfeb4062bfd0c496a08ee9a07e97ad1f0bc2410fc587adab8b59f89293549fd7"
  ],
  "polar": [
    16921484708,
    "4fadf8f29be6de9b2cfa267e005fed2190144fcb092f8e471a5bf4b79d9cff36"
  ]
}
TABLE="Data/Tilesets.rxdata"
LAB="Data/Map8056.rxdata"
DEPTHS="Data/Map8057.rxdata"
HABROOT="Data/blue-paldea-habitat/"
COAST="Data/Map8083.rxdata"
RUNTIME=HABROOT+"Runtime.rb"
ROLE={8002:"mesagoza",8056:"zero_lab",8057:"area_zero_underdepths",8082:"savanna_biome",
      8083:"coastal_biome",8084:"canyon_biome",8085:"polar_biome"}
BIO={"savanna":(8082,"Savanna8082","external_travel","boot_installed","gameplay_tested"),
     "canyon":(8084,"Canyon8084","warps","boot","gameplay"),
     "polar":(8085,"Polar8085","canyon_transition","boot","gameplay")}

def digest(raw): return sha256(raw).hexdigest()

class VerifiedZip:
    def __init__(self,path,expected):
        require(0<path.stat().st_size<=10_000_000,"Invalid source archive size")
        raw=path.read_bytes()
        require(digest(raw)==expected,"Artifact SHA-256 mismatch: "+path.name)
        self.archive=ZipFile(BytesIO(raw))
        self.members={}
        for info in self.archive.infolist():
            name=info.filename
            pure=PurePosixPath(name)
            require(not pure.is_absolute() and '..' not in pure.parts and '\\' not in name and
                info.file_size<=10_000_000 and name.casefold() not in self.members,
                "Unexpected source ZIP entry: "+name)
            self.members[name.casefold()]=info

    def bytes(self,name):
        found=self.members.get(name.casefold())
        require(found and found.filename==name and not found.is_dir(),"Missing exact "+name)
        return self.archive.read(found)

    def receipt(self,name):
        return json.loads(self.bytes(name).decode("utf-8"))

def delta_tables(base,modified):
    require(isinstance(base,list) and isinstance(modified,list) and len(base)==len(modified),
            "No whole-array replacement or growth allowed")
    return [i for i,(left,right) in enumerate(zip(base,modified)) if left!=right]

def alias_safe(table,slot,mid):
    wanted=f"PaldeaApprovedGeometry{mid}".encode()
    return 0<slot<len(table) and table[slot] is not None and table[slot].attrs["@id"]==slot and [
        i for i,v in enumerate(table) if v and v.attrs["@tileset_name"]==wanted]==[slot]

def dimensions(record,key):
    b=record.attrs[key].data
    require(len(b)>=20 and (len(b)-20)%2==0,"Bad tile record array")
    return list(struct.unpack("<"+"H"*((len(b)-20)//2),b[20:]))

def compose_records(base,edits,occupied):
    composite=deepcopy(base)
    claimed=set()
    for mid,slot,table in edits:
        require(mid in occupied and occupied[mid]==slot and list(occupied.values()).count(slot)==1 and slot not in claimed,
                "Conflicting private tileset ownership")
        require(delta_tables(base,table)==[slot] and alias_safe(table,slot,mid) and alias_safe(base,slot,mid),
                "Foreign shared palette edit")
        composite[slot]=table[slot]
        claimed.add(slot)
    require(delta_tables(base,composite)==sorted(claimed) and loads(serialize(composite))==composite,
            "Composed private cells or global arrays changed")
    return composite

def events(obj):
    table=obj.attrs["@events"]
    for eid,actor in table.items():
        require(isinstance(eid,int) and eid>0 and actor.attrs["@id"]==eid,
                "Native event key does not match embedded ID")
        require(0<=actor.attrs["@x"]<obj.attrs["@width"] and 0<=actor.attrs["@y"]<obj.attrs["@height"],
                "Owned event off the original map")
    return table

def page_commands(actor):
    return [c for p in actor.attrs["@pages"] for c in p.attrs["@list"]]

def script_rows(actor):
    return [c.attrs["@parameters"][0] for c in page_commands(actor) if c.attrs["@code"]==355]

def compare_events(before,after,allowed):
    require(set(before)==set(after) and {eid for eid in before if before[eid]!=after[eid]}==set(allowed),
            "A transition changed unrelated owned events")

def floor(obj,shape,tiles):
    w,h=shape
    return {(i%w,i//w) for i,t in enumerate(tiles[:w*h]) if t==385}

def syntax_blobs(z,doc,key):
    for name,expected in doc[key].items():
        require(digest(z.bytes(name))==expected,"Receipt differed from file "+name)

def area_check(src):
    base,cave,entry,chamber,shelf=[src[k] for k in ("base","area","entry","chamber","shelf")]
    b=base.receipt("area-zero-return-receipt.json")
    a=cave.receipt("manifest.json")
    e=entry.receipt("indigo-zero-entry-receipt.json")
    c=chamber.receipt("indigo-glimmora-receipt.json")
    s=shelf.receipt("indigo-local-shelf-receipt.json")
    for pack,receipt,field in [(base,b,"files"),(entry,e,"files"),(chamber,c,"patched_files")]:
        syntax_blobs(pack,receipt,field)
    require(b["qa_only"] and b["preserves_starfall"] and e["preserved_base_elevator"] and e["blocked_after_archive"] and
        e["map_preimages"][LAB]==b["files"][LAB] and e["map_preimages"][DEPTHS]==a["files"][DEPTHS] and
        c["before_map_sha256"]==e["files"][DEPTHS] and c["closed_beyond_first_boss"] and
        not c["glimmora_scene_mounted"] and not c["native_gameplay"] and not e["engine_launched"] and
        not c["isolated_final_chamber"]["physically_connected_to_e09"] and
        not c["isolated_final_chamber"]["exact_final_media_present"] and not s["mounted"] and
        s["before"]==c["patched_files"][DEPTHS] and not s["external_seams_added"],
        "Area Zero receipts are not the exact unarmed chain")
    origin,osh,old=read_cells(base.bytes(LAB))
    admission,ash,new=read_cells(entry.bytes(LAB))
    require(osh==ash and old==new,"Base Zero Lab land or collision was replaced")
    before,after=events(origin),events(admission)
    elite=[k for k,event in before.items() if event.attrs["@name"]==b"Paldea: Zero Lab elevator [QA]"]
    require(len(elite)==1,"Guessed lab elevator identity")
    compare_events(before,after,elite)
    prior=page_commands(before[elite[0]])
    altered=page_commands(after[elite[0]])
    require(altered[-len(prior):]==prior and len(altered)==len(prior)+4 and altered[1].attrs["@code"]==201 and
        altered[1].attrs["@parameters"][:4]==[0,8057,*e["underdepths_apron"]],
        "Original elevator continuation or its guarded native target changed")
    first,ds,t0=read_cells(entry.bytes(DEPTHS))
    final,fs,t1=read_cells(chamber.bytes(DEPTHS))
    require(ds==fs and first.attrs["@tileset_id"]==final.attrs["@tileset_id"],"Deep atlas changed")
    old_ev,new_ev=events(first),events(final)
    chamber_id,cx,cy=c["isolated_final_chamber"]["event"]
    require(set(new_ev)==set(old_ev)|{chamber_id} and chamber_id not in old_ev and
        all(new_ev[i]==row for i,row in old_ev.items()),"Chamber infringes exact return actor")
    owner=new_ev[chamber_id]
    require([owner.attrs["@x"],owner.attrs["@y"]]==[cx,cy] and
        script_rows(owner)==[b"PaldeaIndigoChamberEvent.use(@event_id,get_character(0))"] and
        not any(cmd.attrs["@code"]==201 for cmd in page_commands(owner)),
        "Chamber accidentally transfers between sectors")
    w,h=ds
    proof=c["isolated_final_chamber"]
    floor_final=floor(final,ds,t1)
    arrival,stance=tuple(e["underdepths_apron"]),tuple(proof["stance"])
    require(route(floor_final,arrival,stance) is None and
        set(map(tuple,proof["path"]))<=floor_final and
        route(floor_final,tuple(proof["path"][0]),stance) is not None and
        {i for i,(p,q) in enumerate(zip(t0,t1)) if p!=q}==
           {x+y*w for x,y in proof["added_collision_cells"]},
        "Unsupported E06→E10 path or changed collision planes")
    transfers=[cmd.attrs["@parameters"][:4] for actor in new_ev.values() for cmd in page_commands(actor)
               if cmd.attrs["@code"]==201]
    require(transfers==[[0,8056,*e["laboratory_return"]]],"Underdepths outbound set was widened")
    original_table=cave.bytes(TABLE)
    require(digest(original_table)==a["files"][TABLE],"Original Area Zero table drift")
    return {8056:origin.attrs["@tileset_id"],8057:final.attrs["@tileset_id"]},original_table,{
        "base_lab_sha256":digest(base.bytes(LAB)),"entry_lab_sha256":digest(entry.bytes(LAB)),
        "atlas_sha256":digest(chamber.bytes(DEPTHS)),"base_city_sha256":digest(base.bytes("Data/Map8002.rxdata")),
        "base_untouched_events":len(before)-1,"E06_return_guarded":True,
        "E10_local_floor_cells":len(proof["path"]),"E06_to_E10":False,"E07_E08":False,
        "E09":False,"glimmora":False,"chamber_event_media":False}

def to_points(rows):
    return {tuple(x) for x in rows}

def verify_habitats(src,baseline,occupied):
    plans,edits,runtimes,report=[],[],{},{}
    for role,(mid,name,travel,boot,gameplay) in BIO.items():
        archive=src[role]
        map_path=f"Data/Map{mid}.rxdata"
        plan_path=HABROOT+name+".json"
        receipt=archive.receipt(f"blueberry-{role}-habitat-source.json")
        syntax_blobs(archive,receipt,"files")
        require(receipt["map_id"]==mid and receipt["status"]=="qa_delta_only" and
            all(receipt[k] is False for k in (travel,boot,gameplay)),
            "Unsigned habitat travel or bootstrap")
        native=archive.bytes(map_path)
        new,shape,tiles=read_cells(native)
        slot=new.attrs["@tileset_id"]
        table=loads(archive.bytes(TABLE))
        plan=archive.receipt(plan_path)
        require(plan["format"]==1 and len(plan["maps"])==1 and plan["maps"][0]["map_id"]==mid,
            "Unexpected habitat binding set")
        row=plan["maps"][0]
        require(row["map_sha256"]==digest(native) and tuple(row["shape"])==shape,"Plan does not own exact map")
        reserved=to_points(row["reserved"])
        marked=Counter()
        w,h=shape
        if role=="savanna":
            old_raw=src["walk"].bytes(map_path)
            proof=src["walk"].receipt("blueberry-savanna-walk-source.json")
            require(digest(old_raw)==proof["map_sha256"]==receipt["base"][map_path] and
              not proof["external_travel"] and not proof["caves_open"] and not proof["crispin_trial_armed"],
              "Savanna is an inland approach, never a supported shared gate")
        else:
            old_raw=archive.bytes("preimage/"+map_path)
            require(digest(old_raw)==receipt["preimage"][map_path],
               "Habitat did not carry its exact original map preimage")
        old,old_shape,old_floor=read_cells(old_raw)
        require(old_shape==shape and events(old)==events(new) and
            old.attrs["@tileset_id"]==slot and all(new.attrs[k]==v for k,v in old.attrs.items() if k!="@data"),
            "Habitat changed event/tileset owner")
        for row in row["habitats"]:
            require(row["method"]=="land" and set(row["pools"])=={"scarlet","violet"} and
                all(set(periods)=={"morning","day","evening","night"} for periods in row["pools"].values()),
               "Habitat method or edition overflow")
            positions=to_points(row["cells"])
            require(len(positions)==len(row["cells"]),"Habitat repeats own cells")
            marked.update(positions)
        require(not reserved.intersection(marked) and all(n==1 for n in marked.values()) and
            all(0<=x<w and 0<=y<h and tiles[x+y*w]==386 and old_floor[x+y*w]==385 for x,y in marked) and
            {i for i,(a,b) in enumerate(zip(old_floor,tiles)) if a!=b}=={x+y*w for x,y in marked},
            "Habitat invaded a story/vanilla cell or non-ground plane")
        require(dimensions(table[slot],"@terrain_tags")[386]==241 and dimensions(table[slot],"@passages")[386]==0,
             "Habitat tag or passability conflicts")
        require(mid not in occupied,"Map already has a compositional edit owner")
        occupied[mid]=slot
        edits.append((mid,slot,table))
        runtimes[role]=digest(archive.bytes(RUNTIME))
        report[str(mid)]={"map_sha256":digest(native),"plan_sha256":digest(archive.bytes(plan_path)),
            "slot":slot,"cells":len(marked),"sealed_outbound":True}
        plans.append(plan_path)
    require(len(set(runtimes.values()))==1 and len(set(plans))==len(plans),
       "Habitat runtime collision or duplicate plan name")
    return edits,report,runtimes

def coastal_check(src):
    common,swim,court,lacey=[src[x] for x in ("coastal","swim","court","lacey")]
    notes=[p.receipt(s) for p,s in (
      (common,"blueberry-coastal-class-source.json"),(swim,"blueberry-coastal-swim-source.json"),
      (court,"blueberry-coastal-court-source.json"),(lacey,"blueberry-physical-lacey-duel-source.json"))]
    sw,co,la=notes[1:]
    a0,a1,a2,a3=[p.bytes(COAST) for p in (common,swim,court,lacey)]
    require(digest(a0)==sw["input_sha256"] and digest(a1)==sw["output_sha256"] and
       digest(a2)==co["map_sha256"]=="373b05368bdca5882b6b87657aef2cd8df63e30c7293705e45bf52030c3d8fa3" and
       digest(a3)==la["map_sha256"]=="d03fcc847ede53388d3c53e792d7874b948157daecff047857a2c1544d6f5e15",
       "Coastal lineage changed")
    require(sw["actual_surf_receipt"]=="PaldeaLegendsTrail.swim_receipt?" and
        sw["native_surf_terrain_tag"]==7 and sw["previous_encounters_unchanged"] and not sw["engine_tested"] and
        co["five_question_quiz"] and not co["elite_duel_loaded"] and
        la["requires_earned_quiz"] and la["requires_two_able"] and la["event_id"]==8 and la["stance"]==[11,20] and
        not la["authentic_battle_media_ready"] and not la["elite_duel_launch_armed"] and not la["campaign_installed"],
        "Coastal media/trial state changed")
    def safe_subset(earlier,later):
        e=events(earlier)
        f=events(later)
        require(set(e)<=set(f) and all(e[k]==f[k] for k in e),"Exact prior Coastal actors changed")
    original,_,_=read_cells(a0)
    wet,_,_=read_cells(a1)
    q,qs,c0=read_cells(a2)
    end,es,c1=read_cells(a3)
    safe_subset(original,wet)
    safe_subset(wet,q)
    require(qs==es and c0==c1 and q.attrs["@tileset_id"]==end.attrs["@tileset_id"]
        and q.attrs["@encounter_list"]==end.attrs["@encounter_list"],"Lacey changed arena/encounter geometry")
    qb,eb=events(q),events(end)
    compare_events(qb,eb,[la["event_id"]])
    actor=eb[la["event_id"]]
    require(actor.attrs["@name"]==la["label"].encode() and [actor.attrs["@x"],actor.attrs["@y"]]==[12,20] and
        script_rows(actor)==[b"PaldeaBlueberryPhysicalLaceyDuel.event(@event_id,get_character(0))"],"Lacey dispatcher changed")
    # The older class body is byte-identical to the Surf map preimage, not the global palette.
    # Use the exact later Mask Hunt snapshot; the intervening Teal ending did not edit Tilesets.
    older=loads(common.bytes(TABLE))
    base=loads(src['surf_prior'].bytes(TABLE))
    st=loads(swim.bytes(TABLE))
    slot=end.attrs["@tileset_id"]
    require(alias_safe(st,slot,8083) and slot==sw["slot"] and delta_tables(base,st)==[slot],
          "Coastal Surf changed another map's palette")
    record=st[slot]
    require(dimensions(record,"@terrain_tags")[sw["tile"]]==7 and
        dimensions(record,"@passages")[sw["tile"]]==15,"Coastal Surf no longer native or walking-blocked")
    require(src["swim"].bytes("Graphics/Characters/PaldeaQACoastalSwimMarker.png").startswith(b"\x89PNG\r\n\x1a\n"),
         "Missing signed Surf field marker")
    return st,slot,{"map_sha256":digest(a3),"palette_sha256":digest(swim.bytes(TABLE)),
      "older_class_slots":len(older),"exact_pre_surf_slots":len(base),
      "swim_tiles":len(sw["swim"]),"swim_island_requires_real_titan":True,"quiz_bound":True,
      "lacey_id":la["event_id"],"lacey_duel_armed":False,"actor_sha256":digest(lacey.bytes("blueberry-physical-lacey-duel-source.json"))}

def reject(check,reason):
    try:
        check()
    except ValueError as err:
        require(reason in str(err),"Wrong conflict detected: "+str(err))
    else:
        raise ValueError("Negative proof failed open: "+reason)

def verify(paths):
    register=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_text(encoding="utf-8"))["maps"]
    for mid,name in ROLE.items():
        wanted="paldea:sv:"+name
        require([k for k,v in register.items() if v["id"]==mid]==[wanted] and
          register[wanted]["owner"]=="paldea","Registry double allocation")
    src={role:VerifiedZip(paths/f"{role}.zip",data[1]) for role,data in PINS.items()}
    plateau,zero_table,area=area_check(src)
    coastal_table,cs,coast=coastal_check(src)
    owners={8083:cs}
    original_coastal=deepcopy(coastal_table)
    changes,habitats,runtimes=verify_habitats(src,coastal_table,owners)
    composed=compose_records(coastal_table,changes,owners)
    require(composed[cs]==original_coastal[cs] and coastal_table==original_coastal,
          "In-memory habitat merge overrode Coastal palette")
    # Known hostile combinations must fail even though individual valid inputs pass.
    first=changes[0]
    reject(lambda:compose_records(coastal_table,[first,first],owners),"ownership")
    reject(lambda:compose_records(coastal_table,[(first[0],cs,first[2])],owners),"ownership")
    other=deepcopy(first[2]); other[cs]=None
    reject(lambda:compose_records(coastal_table,[(first[0],first[1],other)],owners),"Foreign")
    reject(lambda:compose_records(coastal_table,[(first[0],first[1],first[2][:-1])],owners),"growth")
    initial,_s,_t=read_cells(src["court"].bytes(COAST))
    latest,_s,_t=read_cells(src["lacey"].bytes(COAST))
    reject(lambda:compare_events(events(initial),events(latest),[]),"unrelated")
    zero=loads(zero_table)
    eligibility={}
    for mid,slot in plateau.items():
        source_matches=alias_safe(zero,slot,mid)
        source_candidates=[i for i,v in enumerate(zero) if v and v.attrs["@tileset_name"]==f"PaldeaApprovedGeometry{mid}".encode()]
        # Map8056 came from a separately regenerated minimal-stock station chain.
        # A mismatch is a real unresolved composition result, not permission to reassign its ID.
        require(mid==8056 or source_matches,"Old Underdepths source row missing")
        owns=alias_safe(coastal_table,slot,mid)
        alternate=[i for i,v in enumerate(coastal_table) if v and v.attrs["@tileset_name"]==f"PaldeaApprovedGeometry{mid}".encode()]
        membership=source_matches and owns and coastal_table[slot]==zero[slot]
        incumbent=coastal_table[slot] if slot<len(coastal_table) else None
        eligibility[str(mid)]={"source_slot":slot,"source_row_verified":source_matches,"area_catalog_slots":source_candidates,
            "other_lineage_slots":alternate,
            "other_lineage_incumbent":incumbent.attrs["@tileset_name"].decode("utf-8") if incumbent else None,
            "shared_record_identical":bool(membership),"cannot_copy_without_final_host":True}
    both=[a for a,b in zip(zero,coastal_table) if a!=b]
    blockers={
       "Data/Tilesets.rxdata":"Foreign lineages are never replaced wholesale; require exact host palette preimages per selected MapID.",
       "Data/Map8002.rxdata":"Base epilogue input is pinned; no matching Academy/postgame host map accepted. Do not overwrite.",
       "Data/MapInfos.rxdata":"Present/approved cross-lane index not witnessed on the final host.",
       "Data/map_connections.dat":"No approved nonlocal seam; preserve final host state.",
       "Data/map_metadata.dat":"New map role and terrain hooks not reconciled against final host metadata.",
       "Data/encounters.dat":"Do not replace any shared engine encounter table for local step-only plans.",
       "Data/Scripts.rxdata":"No signed final runtime/load order combining both source lanes or platform boot proof.",
       "Data/PluginScripts.rxdata":"Native compatibility and plugin ordering on final host not witnessed.",
       "paldea-opening-starter.rb":"Do not concatenate independently staged callbacks; actor/media/receipt dependencies are unresolved.",
       "Data/Map8083.rxdata":"Map ownership and Surf/quiz chain pass; Lacey fight remains media-sealed.",
       "Data/Map8056.rxdata":"Base events preserved and elevator guarded, but isolated Lab palette allocation must be reconciled with the full atlas and host before writing.",
       "Graphics/Tilesets/PaldeaApprovedGeometry8056.png":"Exact standalone Lab rendering bundle is not proven for common host.",
       "Data/Map8057.rxdata":"Entry and chamber local ownership only; E06↔E10 and battle sequences sealed.",
       "Data/Map8082.rxdata":"Dry encounter areas pass; no native central-plaza/outer route or Crispin trial.",
       "Data/Map8081.rxdata and Data/Map8086.rxdata":"Academy and Central Plaza roles are outside this audited local-only bundle.",
       "Data/Map8087.rxdata–Data/Map8091.rxdata":"No common exact cave, club, dorm, cafeteria or classroom/study role preimage; no new mounts.",
    }
    return {"qa_only":True,"nonbootable":True,"output_roles":["manifest"],"native_gameplay":False,
        "installer_or_save_output":False,"allow_merge_production":False,"negative_conflicts_rejected":5,
        "source_archives":PINS,"area_zero":area,"coastal":coast,"habitats":habitats,
        "habitat_runtime_reference_hashes":runtimes,"private_blueberry_slots":owners,
        "blueberry_table_in_memory_sha256":digest(serialize(composed)),
        "foreign_table":{"area_slots":len(zero),"blueberry_slots":len(coastal_table),
                         "overlapping_nonidentical_records":len(both),"lab_and_depths":eligibility},
        "blocked_role_paths":blockers}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    require(not args.output.exists(),"Only a fresh composition receipt can be written")
    report=verify(args.inputs)
    with args.output.open("x",encoding="utf-8") as stream:
        stream.write(json.dumps(report,indent=2)+"\n")
    print("PALDEA_INDIGO_COMPOSITION_PREFLIGHT_OK",json.dumps({
       "area":report["area_zero"],"coastal":report["coastal"],"habitats":report["habitats"],
       "foreign":report["foreign_table"],"private_slots":report["private_blueberry_slots"],"negative":5,
       "bootable":False},sort_keys=True))
