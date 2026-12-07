"""Assemble and read a temporary symbolic Wyndon source pack, never a game."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image

import galar_b08s_wyndon_public_foyer_door as door
import galar_b08u_wyndon_desk_contact as desk
import galar_b08w_wyndon_private_counter as counter
from galar_b05a_route06_terraces import walk
from galar_postwick_pilot import check,dry_cells,loads,map_bytes,table_values
from stage import serialize

Q=Path(__file__).resolve().parent
N=(Q/"galar_b08t_wyndon_door_id_nomination.json")
SOURCE_PATHS=("recortes/forecourt.mapdraft","recortes/public_foyer.mapdraft")
PALETTES=(
    ("palettes/outside.palettedraft","palettes/Outside.png"),
    ("palettes/counter.palettedraft","palettes/BLUE_GALAR_QA_UNBOUND_WYNDON_COUNTER.png"),
)
BLUEPRINT_PATH="clerk.blueprint.json"
DOC="source_manifest.json"
OUTSIDE_PIN="269d26248caa09c44596e0bfcdcd0034f9b39957288461a428875f8c1aca0650"
CLERK_PIN="196dbe6bf2a2d788f6e7f54ea02b9c8c0ed4da0e"


def digest(data):
    return sha256(data).hexdigest()


def encoded(data):
    return (json.dumps(data,sort_keys=True,ensure_ascii=True)+"\n").encode()


def assets(cache):
    raw=counter.raw.exact(cache,counter.raw.TILES)
    outside=loads(raw)[1]
    donor=loads((cache/"Data/Map005.rxdata").read_bytes())
    check(donor.name=="RPG::Map" and donor.attrs["@tileset_id"]==1 and
          outside.name=="RPG::Tileset" and outside.attrs["@id"]==1 and
          outside.attrs["@tileset_name"]==b"Outside","wrong author Outside palette")
    png=(cache/"Graphics/Tilesets/Outside.png").read_bytes()
    check(digest(png)==OUTSIDE_PIN,"wrong exact Outside image")
    outside.attrs["@id"]=0
    staff=desk.pinned(cache/"staff.png",CLERK_PIN)
    with Image.open(BytesIO(staff)) as graphic:
        check(graphic.format=="PNG" and graphic.mode=="RGBA" and graphic.size==(256,256) and
              all(graphic.getchannel("A").crop((x,y,x+64,y+64)).getbbox()
                  for x in range(0,256,64) for y in range(0,256,64)),"clerk artwork changed")
    return serialize(outside),png,digest(staff)


def blueprint(key,staff_digest):
    return {
       "schema":"symbolic_manual_contact_blueprint_1",
       "map_key":key,"map_id":None,"event_id":None,"npc_id":None,
       "asset":{"stock_path":"Graphics/Characters/NPC_SWSH_LeagueStaff_Man.png",
                "git_blob":CLERK_PIN,"sha256":staff_digest,"bound":False},
       "trigger_form":"manual_action","player_site":[30,21],"player_facing":8,
       "one_counter":[30,20],"symbolic_clerk_site":[30,19],"proposed_clerk_facing":2,
       "scope":"initial_semifinals_contact_only","enabled":False,"event_commands":[],
       "registration_handler":None,"script":None,
    }


def compose(cache):
    n=json.loads(N.read_bytes())
    prior=door.proof()
    check(not n["allocation_allowed"] and not n["enabled"] and n["destination_profile"] is None and
          [c["spare_slot_at_pinned_snapshot"] for c in n["candidates"]]==[7098,7099] and
          all(c["state"]=="proposed_unreserved" for c in n["candidates"]) and
          [c["sealed_source_sha256"] for c in n["candidates"]]==list(prior["sealed_geometry_sha256"]),
          "exact still-unreserved B08t proposals required")
    blobs={}
    rows=[door.outside.layout(),door.reception.layout()]
    specs=[]
    sealed=[]
    for i in range(2):
        unchanged,over,floor=door.make_candidate(rows[i],door.MAPS[i],i)
        specs.append(door.signed_data(unchanged,over,i,floor))
        sealed.append(unchanged)
    out,png,staff=assets(cache)
    blobs[PALETTES[0][0]]=out
    blobs[PALETTES[0][1]]=png
    w,h=door.MAPS[1]
    old=table_values(loads(sealed[1]).attrs["@data"])[1]
    def capture(raw,art):
        blobs[PALETTES[1][0]]=raw
        blobs[PALETTES[1][1]]=art
    tile,base,retile,*_=counter.make_clone(cache,old,detached_asset_sink=capture)
    pos=counter.raw.DESK[0]+counter.raw.DESK[1]*w
    desk_edit=old[:pos]+(tile,)+old[pos+1:]
    blobs[SOURCE_PATHS[1]]=map_bytes(w,h,desk_edit,0)
    out_layout=loads(sealed[0])
    out_layout.attrs["@tileset_id"]=0
    blobs[SOURCE_PATHS[0]]=serialize(out_layout)
    keys=[c["key"] for c in n["candidates"]]
    blobs[BLUEPRINT_PATH]=encoded(blueprint(keys[1],staff))
    # Synthetic 201 event sequences from B08s are inspected but never written;
    # the public threshold remains sealed in both source-map payloads.
    for i,link in enumerate(n["public_door"]):
        s=specs[i]
        check(link["from"]==keys[i] and link["to"]==keys[1-i] and
              (link["touch"],link["arrival"],link["arrival_facing"],link["mode"])==
              (list(door.ENDOORS[i]),s[2:4],s[4],"symbolic_player_touch"),
              "door proposal differs from both authenticated reciprocal directions")
    doc={
       "schema":"blue-galar-wyndon-source-pack-detached-1","enabled":False,
       "target_profile":None,"runtime_palette_slots":None,
       "maps":[dict(key=keys[i],map_id=None,source=SOURCE_PATHS[i],
                    palette=list(PALETTES[i]),source_sealed_sha256=digest(sealed[i]))
               for i in range(2)],
       "links":n["public_door"],"links_enabled":False,"clerk_blueprint":BLUEPRINT_PATH,
       "files":{k:digest(v) for k,v in blobs.items()},
    }
    blobs[DOC]=encoded(doc)
    return blobs,doc,sealed,tile


def read_pack(root,trusted,sealed,tile):
    loaded=json.loads((root/DOC).read_bytes())
    check(loaded==trusted and loaded["enabled"] is False and loaded["links_enabled"] is False and
          loaded["target_profile"] is None and loaded["runtime_palette_slots"] is None,
          "detached manifest authorization or expected bytes differ")
    check(set(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())==
          set(loaded["files"])|{DOC},"unexpected runtime or source entry")
    for file,sha in loaded["files"].items():
        check((root/file).is_file() and not (root/file).is_symlink() and
              digest((root/file).read_bytes())==sha,"detached file hash mismatch: "+file)
    floor=[]
    local_palettes=[]
    for i,m in enumerate(loaded["maps"]):
        check(m["map_id"] is None and m["source"]==SOURCE_PATHS[i] and m["palette"]==list(PALETTES[i]),
              "a recorte may resolve only its own logical palette")
        ar=loads((root/m["source"]).read_bytes()).attrs
        src=loads(sealed[i]).attrs
        p=loads((root/m["palette"][0]).read_bytes()).attrs
        check(digest(sealed[i])==m["source_sealed_sha256"] and ar["@tileset_id"]==p["@id"]==0 and
              not ar["@events"] and not ar["@encounter_list"] and
              all(ar[k]==src[k] for k in src if k not in ("@data","@tileset_id")),
              "unbound exact source map now looks like a runtime")
        blob=root/m["palette"][1]
        check(blob.stem.encode()==p["@tileset_name"],"logical palette name does not resolve its own art")
        with Image.open(blob) as art:
            check(art.format=="PNG" and art.width==256,"wrong detached bitmap")
        original=table_values(src["@data"])[1]
        cells=table_values(ar["@data"])[1]
        w,h=door.MAPS[i]
        changes=[idx for idx,(a,b) in enumerate(zip(original,cells,strict=True)) if a!=b]
        x,y=counter.raw.DESK
        check(changes==([] if i==0 else [x+y*w]),"changed map cells outside the sealed desk")
        flags=table_values(p["@passages"])[1]
        f=dry_cells(w,h,cells,flags)
        roles=(door.outside.ROLES,door.reception.indoor.ROLE)[i]
        role_flags=[0]*(max(v[0] for v in roles.values())+1)
        for id_,mask,_ in roles.values():
            role_flags[id_]=mask
        check(f==dry_cells(w,h,original,role_flags) and door.ENDOORS[i] not in f and
              set(door.SIDE_LOCKS[i]).isdisjoint(f),"sealed thresholds or floor changed")
        if i==0:
            priorities=table_values(p["@priorities"])[1]
            tags=table_values(p["@terrain_tags"])[1]
            check(all((flags[k]&15,priorities[k],tags[k])==(mask,0,tag)
                      for k,mask,tag in roles.values()) and tile not in cells,
                  "exact Outside role or private palette isolation changed")
        else:
            atlas={pt:flags[cells[pt[0]+pt[1]*w]] for pt in ((xx,yy) for yy in range(h) for xx in range(w))}
            check(cells[x+y*w]==tile and flags[542]==15 and flags[tile]==143 and
                  {p for p,v in atlas.items() if v&128}=={counter.raw.DESK} and
                  {(pt,d) for pt in f for d in counter.raw.DELTA if counter.raw.action(pt,d,atlas)}==
                      {(desk.A,8)},"unbound desk interaction leaks through non-desk tiles")
        floor.append(f)
        local_palettes.append(p["@tileset_name"])
    check(len(set(local_palettes))==2 and walk(door.LAND[1],floor[1])[desk.A]==16,"incorrect scoped palette or foyer path")
    plan=json.loads((root/BLUEPRINT_PATH).read_bytes())
    check(plan==blueprint(loaded["maps"][1]["key"],plan["asset"]["sha256"]) and
          all(plan[i] is None for i in ("map_id","event_id","npc_id","script","registration_handler"))
          and not plan["asset"]["bound"] and not plan["enabled"] and not plan["event_commands"],
          "real staff binding, script or registration in inert source")
    return {"signed_file_hashes":loaded["files"],"read_back_recortes":2,"logical_palettes":2,
            "symbolic_door_links":2,"door_cells_remain_sealed":2,"runtime_door_events":0,
            "foyer_static_dry_cells":len(floor[1]),"foyer_desk_walk_steps":16,
            "clerk_blueprints_without_events_or_ids":1,"exterior_written_cells":0,"foyer_retiled_cells":1,
            "marker":"MAPID_GALAR_B08X_TEMPORARY_SYMBOLIC_SOURCE_ROUNDTRIP",
            "runtime_palette_mount_verified":False,"installed":False,"events":0,"native":False}


def prep(root,blobs):
    check(root.is_dir() and not any(root.iterdir()),"must use a fresh disposable source-only location")
    for key,raw in blobs.items():
        p=root/key
        check(p.resolve().is_relative_to(root.resolve()),"output escapes private temporary directory")
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:
            f.write(raw)


def qa(cache):
    expected,manifest,sealed,tile=compose(cache)
    with TemporaryDirectory(prefix="blue-galar-b08x-") as t:
        root=Path(t)
        prep(root,expected)
        r=read_pack(root,manifest,sealed,tile)
        rejects=0
        for path in (SOURCE_PATHS[1],PALETTES[1][1],BLUEPRINT_PATH):
            q=root/path
            q.write_bytes(expected[path]+b"\0")
            try:
                read_pack(root,manifest,sealed,tile)
            except ValueError as exc:
                check("hash mismatch" in str(exc),"unexpected tamper reason")
                rejects+=1
            else:
                raise ValueError("tampered source was accepted: "+path)
            q.write_bytes(expected[path])
        check(rejects==3 and read_pack(root,manifest,sealed,tile)==r,"temporary digest validation not stable")
    check(not root.exists(),"temporary source tree was not removed")
    return {**r,"tamper_rejections":rejects,"temporary_tree_deleted":True,"external_artifacts":0}


if __name__=="__main__":
    cache=Path(sys.argv[1])
    print(json.dumps({**desk.engine(cache),**qa(cache)},sort_keys=True),flush=True)
