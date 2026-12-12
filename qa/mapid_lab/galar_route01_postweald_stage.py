"""G01W source-only geometry and detached Route 1 scene bindings.

Reuses exact G01V ancestry and its authored Map7011 assets. Does not alter
maps/passage, mount an RPG::Event, add encounters, or attest gameplay.
"""
from collections import deque
from hashlib import sha1, sha256
from pathlib import Path
import json
import sys

import galar_postwick_pilot as gon
import galar_postwick_v3_route1_pair as core

G01V="6fe69a3ab5853f4a096ed94f9ebb4e69d327a9bc"
ART_REF="afba0a498a201e47988aae85801aac0c7731a019"
ART_BLOB="f53b138f5bc0026f9d34a9ecf6d007824f417452"
ART_STEM="01-rota-01-v2.json"  # V2 archive geometry reused by exact reviewed V3 runtime recipe.
MAP_SHA="6b1aea56d138cc79dc30d2e4f5e50639ca12bc5fa1f247a45eac01e4c0144e07"
ROLE_SHA="fdca4ef667c4db9cec85ea57a815d530b3404a1f44a34eee81f451d7c0f3360c"
DIMS=(30,26)
DB={"south_potion": (7261,(21,20),(21,19),2,":POTION",1),
    "east_paralyze_heal":(7262,(25,12),(26,12),4,":PARALYZEHEAL",2)}
ACTOR={7263:(13,16),7264:(14,16),7265:(15,16)}
MIDDLE={(14,17):8,(14,15):2}
OCCLUDED={(18,18),(21,17),(22,17),(23,16)}
SOUTH,NORTH=(14,24),(17,1)
P={"Object ball": "75bea291f75b6ce2ba9c03fd93cc9c060a9b9e7b",
   "Followers/WOOLOO": "a84305320f8b42240387b7cb2b1a2a10d86ea58f"}
DIR={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}

def need(ok,why):
    if not ok:raise ValueError(why)

def git_blob(raw):
    return sha1((f"blob {len(raw)}\x00").encode()+raw).hexdigest()

def sha(raw):
    return sha256(raw).hexdigest()

def distance(start,m,traversable,masks):
    q=deque([start]); ds={start:0}
    need(start in traversable,"start not walkable")
    while q:
        x,y=q.popleft()
        for b,dx,dy,opp in core.MASK_STEPS:
            a,c=x+dx,y+dy
            if (a,c) in traversable and (a,c) not in ds and not (masks[y][x]&b or masks[c][a]&opp):
                ds[a,c]=ds[x,y]+1;q.append((a,c))
    return ds

def runtime_sources(stock):
    sources={"qa/mapid_lab/galar_g01v_windows_weald_rescue.rb":"89a6962b9621ccde236aa3de833ecd6cfedae48b",
        "scripts/regions/GalarRoute01Pickups.rb":"5aa8e54e8bbe1c6c928dab0f0b4073227ebc2ceb"}
    opened={}
    for name,digest in sources.items():
        b=(stock/name).read_bytes()
        need(git_blob(b)==digest, "source not exact G01V")
        opened[name]=b
    rb,items=opened.values()
    need(all(x in rb for x in (b"c.read_mom($PokemonGlobal)",b"c.read_weald($PokemonGlobal)",b"initial+5",
        b"gift[:starter_personal_id]==hop[:starter_personal_id]",b"Dir.empty?(@saves)")), "G01V gift contract changed")
    need(all(x in items for x in (b"REVISION_PINS = {}.freeze",b"eligible_owner",b"@read_weald_receipt.call($PokemonGlobal)",
        b"return :bag_refused",b"bag.add_all(item,qty)",b"meta.instance_variable_set(STATE_IVAR,receipt)")), "G01H expectations changed")

def run(art,original,stock,out):
    runtime_sources(stock)
    refs=art.read_bytes()
    need(art.name==ART_STEM and git_blob(refs)==ART_BLOB,"wrong signed source sheet")
    data=json.loads(refs)
    need(tuple(data["dimensoes_grade"])==DIMS,"source map dimensions changed")
    g=data["geometria"]; m=g["rows"]
    raw,template,source_roles=core.prior.palette_inputs(original)
    lays,masks,grass=core.route_layers(g,raw);masks[0][17]&=~8 # actual G01M/G01V attached Wedgehurst.
    native,role,palette=core.materialize(lays,masks,grass,template,source_roles,2,"QA_Galar_Peer_7011")
    need(sha(native)==MAP_SHA and sha(gon.serialize(role))==ROLE_SHA,"native no-events route preimages changed")
    native_map=gon.loads(native)
    need(not native_map.attrs["@events"] and not native_map.attrs["@encounter_list"],"passive base unexpectedly active")
    p={(x,y) for y,row in enumerate(m) for x,c in enumerate(row) if c=="P"}
    r={(x,y) for y,row in enumerate(m) for x,c in enumerate(row) if c=="R"}
    walk=p|r|grass
    covered={t for t in walk if lays[2].getpixel((t[0]*32+16,t[1]*32+16))[3]!=0}
    need(covered==OCCLUDED and len(grass)==42,"visual props/grass changed")
    valid=walk-covered
    items={v[1] for v in DB.values()}
    blockers=set(ACTOR.values())
    for i,xy,stand,facing,item,qty in DB.values():
        dx,dy=DIR[facing]
        need(xy==(stand[0]+dx,stand[1]+dy) and {xy,stand} <= r and {xy,stand} <= valid and
             i not in ACTOR and masks[stand[1]][stand[0]]<15 and masks[xy[1]][xy[0]]<15,"bad item/stand binding")
    need(blockers <= p and blockers <= valid and set(MIDDLE) <= p and not (items & blockers), "wrong flock sites")
    need(all((x,y+dy) in p for x,y in blockers for dy in (1,-1)), "empty dry cut")
    need({NORTH,SOUTH} <= p and distance(SOUTH,m,p,masks).get(NORTH)==26 and
         distance(NORTH,m,p,masks).get(SOUTH)==26,"base dry route changed")
    need(NORTH not in distance(SOUTH,m,(p|r)-blockers-covered,masks) and
         SOUTH not in distance(NORTH,m,(p|r)-blockers-covered,masks),"flock not an actual grassy detour")
    only=valid-blockers;to=distance(SOUTH,m,only,masks);back=distance(NORTH,m,only,masks)
    need((to.get(NORTH),back.get(SOUTH))==(42,42),"conservative 42-step bypass not validated")
    both=valid-blockers-items;to=distance(SOUTH,m,both,masks);back=distance(NORTH,m,both,masks)
    need((to.get(NORTH),back.get(SOUTH),to.get(DB["south_potion"][2]),to.get(DB["east_paralyze_heal"][2]))
         ==(44,44,12,24),"bypass or approaches not safe with both items still present")
    report={"schema":"galar-g01w-route01-postweald-detached-v1","native_ancestor":G01V,"art_ref":ART_REF,"mapid":7011,
      "map_sha256":MAP_SHA,"role_sha256":ROLE_SHA,"dims":DIMS,"wooloo_cap_dry_shortcut":ACTOR,
      "middle_contact_by_facing":[[p,d] for p,d in sorted(MIDDLE.items())],
      "initial_and_after_sonia_dry_steps":26,"detour_each_way_while_flock":42,"detour_each_way_with_both_items_solid":44,
      "item_approaches_from_south_steps":{"south_potion":12,"east_paralyze_heal":24},
      "item_bindings":DB,"stock_sprite_blob_ids":P,"covered_centers_excluded":sorted(covered),"grass_candidate_cells":len(grass),
      "sonia_actor_candidate": [7024,15,8],"sonia_stand_candidate":[7024,15,9,8],
      "wedgehurst_identity":7001,"history_gate":"galar.story.post-weald-mom-balls.v1",
      "guarded_pickup_reader_returns":"galar.story.initial-weald-return.v1","native_slots_tested":0,
      "postweald_dex_receipt_available":False,"live_events":0,"installer":False,"game_exe":False}
    text=json.dumps(report,indent=2)+"\n"
    with out.open("x",encoding="utf8") as f:f.write(text)
    print("MAPID_GALAR_G01W_ROUTE01_STAGED map=7011 dry=26 bypass=44 items=2 encounters=false mounted=false native=false")

if __name__=="__main__":
    if len(sys.argv)!=5:raise SystemExit("usage: galar_route01_postweald_stage.py SIGNED_ROUTE_JSON DONOR_RAR G01V_ROOT OUT_JSON")
    run(*map(Path,sys.argv[1:]))
