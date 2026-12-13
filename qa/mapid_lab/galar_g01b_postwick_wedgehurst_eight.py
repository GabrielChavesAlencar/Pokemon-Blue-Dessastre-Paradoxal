"""Join the approved Postwick home, opening doors and existing Wedgehurst package in one detached Windows-shaped tree."""
import json,os,re,subprocess,sys
from pathlib import Path
import galar_g02_wedgehurst_lab_stage as lab
import galar_g01o_postwick_home as housing
import galar_g01b_wedgehurst_six_assembly as six
import galar_g02_sonia_native_pages as pages
from galar_g02_six_map_bundle import check_cell
from galar_g03_first_mine_materialize import flags,dry_visual_actor

WIRE=[[7000,b"N",32,7011,b"S",14],[7011,b"N",17,7001,b"S",16]]
OPEN={(7000,32,0,8),(7011,14,25,1),(7011,17,0,8),(7001,16,46,1)}
HOME_PINS=("ed0bedf12f07ff25f84acf70d4525200697af9c7","980f77684da1663404de82bd36e87d9af2d7706f")

def home_reconstruction(inside,seed):
    meta=(inside/(housing.SLUG+".json")).read_bytes()
    picture=(inside/(housing.SLUG+".png")).read_bytes()
    d=json.loads(meta)
    lab.need((lab.blob(meta),lab.blob(picture))==HOME_PINS and lab.sha(picture)==housing.REFERENCE
      and d["dimensions_cells"]==[39,14] and d["south_exit_span"]==[[14,13],[15,13]]
      and d["room_order_west_to_east"]==["sala","entrada","cozinha","quarto"]
      and d["native_interior_atlas_sha256"]==housing.ATLAS,"approved house changed")
    in_atlas,_,_=lab.donor_interior(seed)
    _,outside_role,outside_tables=lab.layer.prior.palette_inputs(seed)
    layers=housing.render(in_atlas)
    from PIL import Image
    import io
    source=Image.open(io.BytesIO(picture)).convert("RGBA")
    donned=layers[2].crop((98,244,194,290))
    keep=[(a,b) for a,b in zip(donned.get_flattened_data(),source.crop((98,244,194,290)).get_flattened_data()) if a[3]]
    lab.need(len(keep)==4392 and all(a==b for a,b in keep),"approved house couch no longer matches")
    masks,floor=housing.home_topology()
    lab.need({(7,7),(14,12)}<=set(floor) and (14,13) not in floor,"no valid start or house doorway")
    body,role,atlas=lab.layer.materialize(layers,masks,set(),outside_role,outside_tables,1,housing.NAME)
    return body,role,lab.visual.png(atlas)

def door(eid,xy,label,target,at,direction):
    return pages.action(eid,*xy,label,[pages.cmd(201,0,0,target,*at,direction,0),pages.cmd(0,0)])

def build(stock,outside,inside,archive,dex,dex_bytes,out):
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir()
      and not out.resolve().is_relative_to(lab.gon.ROOT),"fresh hosted scratch required")
    out.mkdir()
    cohort=out/"cohort"
    six.assembly(stock,outside,inside,archive,dex,dex_bytes,cohort)
    ctx=lab.gon
    data=cohort/"Data"
    gfx=cohort/"Graphics"/"Tilesets"
    manifest=json.loads((cohort/"receipt.json").read_bytes())
    known=set(r["id"] for r in manifest["maps"].values())
    lab.need(known=={7001,7011,7012,7024,7025,7098} and manifest["active_load"] is False and
      manifest["upstream_start_not_included"]==[7000,7021],"invalid six-map package")
    registry=json.loads(Path(__file__).with_name("extended_registry.json").read_bytes())["maps"]
    for key,mid in (("postwick",7000),("player_home",7021)):
        row=registry["galar:swsh:"+key]
        lab.need((row["id"],row["state"],row["owner"])==(mid,"reserved","galar"),"incorrect Postwick registry row")
    basename=cohort/"raw-chapter"/"base_opening"/"opening"
    pg=(basename/"Data"/"Map7000.rxdata").read_bytes()
    pgrole=ctx.loads((basename/"Data"/"Tilesets.rxdata").read_bytes())[1]
    pgatlas=(basename/"Graphics"/"Tilesets"/(pgrole.attrs["@tileset_name"].decode()+".png")).read_bytes()
    hm,hmrole,hmatlas=home_reconstruction(inside,archive)
    check_cell(pg,pgrole,(9,17),(9,18),8)
    check_cell(hm,hmrole,(14,13),(14,12),2)
    lab.need(dry_visual_actor(pg,pgrole,(42,15),(42,16),8),"missing dry Leon yard approach")
    pg_events={1:door(1,(9,17),"GALAR_POSTWICK_PLAYER_HOME",7021,(14,12),8),
      2:pages.action(2,42,15,"GALAR_B01_LEON_STARTER_YARD",
            [pages.cmd(355,0,b"BlueGalarApprovedOpening.offer_starter!(self) if defined?(BlueGalarApprovedOpening)"),
             pages.cmd(0,0)],"NPC_SWSH_Leon")}
    hm_events={1:door(1,(14,13),"GALAR_POSTWICK_HOME_SOUTH_EXIT",7000,(9,18),2)}
    roles=ctx.loads((data/"Tilesets.rxdata").read_bytes())
    old_roles=list(roles)
    idx=ctx.loads((data/"MapInfos.rxdata").read_bytes())
    old_index=dict(idx)
    tree=subprocess.check_output(["git","-C",str(stock),"ls-tree","-r","--name-only","HEAD"],text=True).splitlines()
    occupied={int(m[1]) for f in tree if (m:=re.fullmatch(r"Data/Map(\d+)\.rxdata",f,re.I))}
    lab.need(not ((set(idx)|occupied)&{7000,7021}),"would overwrite an existing map")
    added={}
    for m,raw,role,atlas,label,parent,events in (
        (7000,pg,pgrole,pgatlas,"Galar - Postwick",0,pg_events),
        (7021,hm,hmrole,hmatlas,"Galar - Casa de Postwick",7000,hm_events)):
        model=ctx.loads(pages.mount_only_pages(raw,events))
        model.attrs["@tileset_id"]=role.attrs["@id"]=len(roles)
        roles.append(role)
        idx[m]=ctx.obj("RPG::MapInfo",name=label.encode(),parent_id=parent,order=len(idx)+1,
              expanded=False,scroll_x=0,scroll_y=0)
        dest=data/f"Map{m}.rxdata"
        gfxfile=gfx/(role.attrs["@tileset_name"].decode()+".png")
        body=ctx.serialize(model,extra_classes=pages.RULES)
        with dest.open("xb") as f:f.write(body)
        with gfxfile.open("xb") as f:f.write(atlas)
        added[m]={"body":lab.sha(body),"atlas":lab.sha(atlas),"events":sorted(events)}
    lab.need(roles[:len(old_roles)]==old_roles and {m:idx[m] for m in old_index}==old_index,
             "earlier maps or roles changed")
    (data/"Tilesets.rxdata").write_bytes(ctx.serialize(roles))
    (data/"MapInfos.rxdata").write_bytes(ctx.serialize(idx))
    outbound=set()
    walk_data={}
    for m in (7000,7011,7001):
        raw=(data/f"Map{m}.rxdata").read_bytes()
        attrs=ctx.loads(raw).attrs
        role=roles[attrs["@tileset_id"]]
        walk_data[m]=flags(raw,role)
        w,h=attrs["@width"],attrs["@height"]
        for (x,y),tiles in walk_data[m].items():
            if not tiles:continue
            for bit,dx,dy,_ in lab.DIRS:
                if (not (0<=x+dx<w and 0<=y+dy<h)) and all((b&bit)==0 for b,_ in tiles):
                    outbound.add((m,x,y,bit))
    lab.need(outbound==OPEN,"opening package lost a seam or gained an unauthorized crossing")
    conn_raw=(stock/"Data"/"map_connections.dat").read_bytes()
    earlier=ctx.loads(conn_raw)
    all_ids=known|set(added)
    lab.need(all(not ({c[0],c[3]}&all_ids) for c in earlier),"existing stock connection collision")
    conn=ctx.serialize(earlier+WIRE)
    lab.need(ctx.loads(conn)==earlier+WIRE,"native wire order changed")
    (data/"map_connections.dat").write_bytes(conn)
    pbs=cohort/"PBS";pbs.mkdir()
    old_pbs=(stock/"PBS"/"map_connections.txt").read_bytes()
    newline=b"\r\n" if b"\r\n" in old_pbs else b"\n"
    sep=b"" if old_pbs.endswith(b"\n") else newline
    wiretext=newline.join(b",".join(str(p).encode() if isinstance(p,int) else p for p in row) for row in WIRE)
    (pbs/"map_connections.txt").write_bytes(old_pbs+sep+wiretext+newline)
    for q in manifest["maps"].values():
        lab.need(lab.sha((data/f'Map{q["id"]}.rxdata').read_bytes())==q["sha256"],
                 "modified one of the original six maps")
    (out/"receipt.json").write_text(json.dumps({"scope":"detached Windows opening data; not an installed game",
         "maps":sorted(all_ids),"upstream_maps":added,"direct_start_location":[7021,7,7],
         "wedgehurst_manifest_sha256":lab.sha((cohort/"receipt.json").read_bytes()),"opening_wire_sha256":lab.sha(conn),
         "existing_wires_unchanged":True,"physical_home_door_pairs":1,"game_code_loaded":False,
         "new_game_enabled":False,"hop_battle":False,"weald_loaded":False,"native":False,"installer":False},
          sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G01B_POSTWICK_WEDGEHURST_EIGHT_ROLES_OK maps=8 doors=2 seams=4 stock_preserved=true native=false installer=false")

if __name__=="__main__":
    build(*map(Path,sys.argv[1:]))
