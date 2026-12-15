"""Author the late Weald altar approach on Map7022's signed art, not a second forest."""
from hashlib import sha256
import importlib.util,json,os,sys
from pathlib import Path
import galar_g01b_weald_nine_roles as baseline
import galar_g02_wedgehurst_lab_stage as lab
import galar_g02_sonia_native_pages as pages
from galar_g02_six_map_bundle import check_cell
from galar_g02_south_delta import load_checked

ID=7689
ALTAR,STAND,FACE=(22,9),(22,10),8
PINS=((155,163,154),(167,176,166),(180,188,178))
EXPECTED={7022,7201,7202,7203,7204,7205,7206,7207,7211,7212}
def ck(v,m):
    if not v:raise ValueError(m)
def sha(v):return sha256(v).hexdigest()
def stage(stock,art,inside,seed,dex,dex_data,forest,chapter,cast,out):
    root=Path(os.environ["RUNNER_TEMP"]).resolve()
    ck(os.getenv("GITHUB_ACTIONS")=="true" and out.resolve().parent==root and seed.resolve().parent==root and
       not out.exists() and not out.is_symlink(),"fresh hosted source candidate only")
    old=root/"g07-weald-opening-unchanged"
    baseline.stage(stock,art,inside,seed,dex,dex_data,forest,chapter,cast,old)
    r=json.loads((old/"receipt.json").read_bytes())
    ck(not (r["native"] or r["installer"] or r["runtime_attached"] or r["new_game_enabled"]) and
       r["forest_plane"]==baseline.WEALD and r["weald_outer_sealed"] and r["overlay"]["cast_verified"],
       "untouched opening roster is required")
    base=load_checked(old/"cohort/Data","Map7022.rxdata",r["overlay"]["maps"]["7022"])
    view=lab.gon.loads(base).attrs
    ck(set(view["@events"])==EXPECTED and not view["@encounter_list"],"G01 forest roles or encounter data changed")

    path=forest/"qa/mapid_lab/galar_weald_v2_stage.py"
    ck(lab.blob(path.read_bytes())=="0c53410314205b5445f42e290167470ab303d6f9","reference compiler not the attested one")
    spec=importlib.util.spec_from_file_location("late_signed_weald",path)
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    pic=helper.exact_inputs(art)
    early_mask,early,grass=helper.early_topology(pic)
    donor,template,tables=helper.prior.palette_inputs(seed)
    layers=helper.render(donor)
    W,H=helper.W,helper.H
    ck(len(early)==374 and ALTAR not in early and STAND not in early and early_mask[10][22]==15,
       "opening chapter already reaches the altar")
    def pixel(x,y):return pic.getpixel((x*32+16,y*32+16))[:3]
    ck(pixel(*ALTAR)==(65,92,89) and all(pixel(x,y)==PINS[y-10]
       for x in range(20,24) for y in range(10,13)),
       "approved lit stairs or altar face moved")
    # Search only the western late approach clearly shown on the board.
    # Avoid trail interruptions planted with grass and bridge railings.
    def coverage(x,y):
        return sum(helper.traversable(pic.getpixel((x*32+a,y*32+b)))
                   for a in range(8,25,4) for b in range(8,25,4))
    added={(x,y) for x in range(4,24) for y in range(13,35)
           if coverage(x,y)>=9 and (x,y) not in grass and layers[2].getpixel((x*32+16,y*32+16))[3]==0}
    # One narrow elbow on the painted left branch has eight dry witnesses,
    # all at the lower edge where the right-hand junction actually joins.
    # Do not lower the threshold for open water/woods everywhere.
    elbow=(9,34)
    ck(pixel(*elbow)==(81,104,95) and coverage(*elbow)==8 and
       all(helper.traversable(pic.getpixel((9*32+i,34*32+24))) for i in range(8,25,4)) and
       layers[2].getpixel((9*32+16,34*32+16))[3]==0,
       "no authenticated dry elbow from the old fork")
    added.add(elbow)
    added|={(x,y) for x in range(20,24) for y in range(10,13)
            if layers[2].getpixel((x*32+16,y*32+16))[3]==0}
    reachable=helper.distances(helper.WEALD_STAND,set(early)|added)
    dry=set(reachable)
    ck(STAND in dry and ALTAR not in dry and set(early)<dry and len(dry-set(early))>=30 and
       not dry&grass and not any(x in (0,W-1) or y in (0,H-1) for x,y in dry),
       "no approved safe north path, unexpectedly open outer edge, or tall grass")
    ck((22,11) in dry and (22,12) in dry and (22,13) in dry and (22,14) in dry,"stair approach is detached")
    masks=[[15]*W for _ in range(H)]
    for x,y in dry:
        masks[y][x]=sum(bit for bit,dx,dy,_ in helper.DIRS if (x+dx,y+dy) not in dry)
    body,role,atlas=helper.pair.materialize(layers,masks,set(),template,tables,1,helper.NAME+"_Postgame")
    checked=lab.gon.loads(body)
    dims,ids=lab.gon.table_values(checked.attrs["@data"])
    flags=lab.gon.table_values(role.attrs["@passages"])[1]
    tg=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
    ck(dims==(3,W,H,3) and atlas.height<15360 and
       all((flags[v]&15)==masks[(i//W)%H][i%W] and tg[v]==0 for i,v in enumerate(ids) if v),
       "postgame palette drifted or creates encounters")
    check_cell(body,role,ALTAR,STAND,FACE)
    check_cell(body,role,helper.WEALD_CAP,helper.WEALD_STAND,6)
    ck(all(v==checked.attrs[k] for k,v in view.items() if k not in ("@tileset_id","@data","@events")),
       "unrelated map data changed in postgame-only variant")
    # Retain all G01 pages exactly. Event predicates remain their existing
    # owner's responsibility; this variant will not be loaded until a host
    # separately authenticates both art and champion progression.
    checked.attrs["@events"]=dict(view["@events"])
    preserved=lab.gon.serialize(checked,extra_classes=pages.RULES)
    evt=pages.action(ID,*ALTAR,"GALAR_G07_WEALD_ALTAR",[
        pages.cmd(355,0,b"BlueGalarWealdPostgame.offer(self) if defined?(BlueGalarWealdPostgame)"),pages.cmd(0,0)])
    new=pages.mount_only_pages(preserved,{ID:evt})
    after=lab.gon.loads(new).attrs
    ck(after["@events"]=={**view["@events"],ID:evt} and sha((old/"cohort/Data/Map7022.rxdata").read_bytes())==sha(base),
       "existing opening map or cast was modified")
    out.mkdir()
    (out/"Map7022-late.candidate.rxdata").write_bytes(new)
    (out/"Map7022-late-role.rxdata").write_bytes(lab.gon.serialize([None,role]))
    (out/"Map7022-late-atlas.png").write_bytes(helper.r01.png(atlas))
    (out/"receipt.json").write_text(json.dumps({
      "existing_reserved_map_id":7022,"opening_unchanged":sha(base),"late_candidate":sha(new),"late_active":False,
      "dry_before":len(early),"dry_late":len(dry),"approach_steps":reachable[STAND],"preserved_event_ids":sorted(EXPECTED),
      "shared_altar":{"id":ID,"at":ALTAR,"stand":STAND,"face":FACE},
      "story_events":["weald_hop","weald_brother","weald_hop_final"],"new_ids":0,"active_transfers":0,
      "native":False,"installer":False},sort_keys=True)+"\n",encoding="utf-8")
    print(f"MAPID_GALAR_G07_WEALD_ALTAR_LATE_VARIANT_SOURCE_OK opening_cells=374 late_cells={len(dry)} retained_events=10 held_actions=1 native=false")
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
