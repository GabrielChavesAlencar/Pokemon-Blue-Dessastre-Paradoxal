"""Hosted native rail proof after the exact Galar opening/Band sequence."""
from contextlib import contextmanager
import importlib
import inspect
import json
import os
from pathlib import Path
import sys

import galar_g02_native_hop_band_qa as quest
import galar_g02_wild_corridor_pack as land_pack
import galar_motostoke_native_roombuilder as room_builder
import galar_motostoke_native_blueprint as city_pages
import galar_budew_native_mount as budew_mount
from galar_g02_wild_corridor_pack import SIGN_SPRITE, audit, compose, compile_events, sign_png
RAIL_IDS={**land_pack.RAIL_IDS,"motostoke_center":7100,"motostoke_lobby":7101,"motostoke_hotel":7102}
RAIL_CONTACTS=land_pack.RAIL_CONTACTS
early=quest.early
base=early.base
R=base.ROOT
z=base.z
F=R/"qa/mapid_lab"
RAIL=R/"approved_g02_rail"
LAND=R/"approved_g02_wild_land"
MOTO_SRC=R/"approved_g02_motostoke_story"
BUDEW_SRC=R/"approved_g02_budew_ceremony"
OUTSIDE=R/"approved_galar_rail_exteriors/docs/mapas-aprovados/galar/exteriores-v3"
INSIDE=R/"approved_galar_home/docs/galar/interiores-v1"
MARKER="MAPID_GALAR_G02_NATIVE_BUDEW_REAL_BLACKOUT_RETURN_AND_HOP_MULTI_OK"
OLD_ASSEMBLE=quest.assemble
OLD_OVERLAY=quest.overlay
OLD_EXTEND=early.extend
OLD_PATCH=early.patch
archive=None
proofs=None

def digest_manifest(manifest):
    mk=lambda h,fields:[[k,*[v[f] for f in fields]] for k,v in sorted(h.items())]
    data=["galar.wedgehurst.center-route2-magnolia.v1",mk(manifest["maps"],("id","size","sha256")),
          mk(manifest["transitions"],("depart","arrive","facing","contact")),list(sorted(manifest["actors"].items())),35,
          manifest["regional_list_digest"]]
    manifest["contract_digest"]=base.sha(base.packed(data))
    names=("catalog_digest","regional_list_digest","stock_dex_digest","file_a_digest","contract_digest")
    return ("\n".join([manifest["maps"][k]["sha256"] for k in ("r01","town","lab","center","r02","magnolia")]+
             [manifest[k] for k in names])+"\n").encode()

def extend(game,profile,changed,added,manifest):
    changed,added,manifest=OLD_EXTEND(game,profile,changed,added,manifest)
    root=profile/"rail-staged"
    root.mkdir()
    sys.path.insert(0,str(RAIL/"qa/mapid_lab"))
    halls=importlib.import_module("galar_g02_station_pair_layers")
    meetup=importlib.import_module("galar_g02_meetup_layers")
    sonia=importlib.import_module("galar_g02_sonia_native_pages")
    pack=importlib.import_module("galar_g02_six_map_bundle")
    hs=root/"halls";ms=root/"meetup"
    halls.stage(INSIDE,archive,hs)
    meetup.stage(OUTSIDE,archive,ms)
    for f,prior in ((hs/"receipt.json",proofs[0]),(ms/"receipt.json",proofs[1])):
        actual=json.loads(f.read_bytes())
        # Passage and geometry must be byte-identical across runners. The
        # donor PNG encoding is not relied upon for role identity here.
        base.check(actual==prior,"exact approved railway/meadow compilation differs")
    sys.path.insert(0,str(LAND/"qa/mapid_lab"))
    axial=importlib.import_module("galar_g02_axewell_land_layers")
    motostoke=importlib.import_module("galar_g02_motostoke_city_layers")
    xs=root/"axial";cs=root/"motostoke"
    axial.stage(OUTSIDE,archive,xs)
    motostoke.stage(OUTSIDE,archive,cs)
    for f,prior in ((xs/"receipt.json",proofs[2]),(cs/"receipt.json",proofs[3])):
        base.check(json.loads(f.read_bytes())==prior,"approved Wild Area/City rebuild does not match accepted exact evidence")
    idx=game/"Data/MapInfos.rxdata"
    roles=game/"Data/Tilesets.rxdata"
    rows=base.loads(changed[idx])
    catalog=base.loads(changed[roles])
    audit(RAIL_IDS,game,rows,base.loads,base.check)
    register=json.loads((MOTO_SRC/"qa/mapid_lab/extended_registry.json").read_bytes())
    room_builder.audit(base,game,rows,register)
    budew_mount.assert_slot(base,game,rows,register)
    sys.path.insert(0,str(MOTO_SRC/"qa/mapid_lab"))
    room_candidates=importlib.import_module("galar_g02_motostoke_room_layers")
    lobby,lobby_role,lobby_png=room_builder.detach_lobby(base,room_candidates,INSIDE,archive,root/"moto-rooms",proofs[4])
    center,center_role=room_builder.template_center(base,added[game/"Data/Map7098.rxdata"],catalog,manifest["maps"])
    sys.path.insert(0,str(BUDEW_SRC/"qa/mapid_lab"))
    hotel_plan=importlib.import_module("galar_budew_native_blueprint")
    hotel_data=root/"moto-rooms"
    hotel_raw=(hotel_data/"budew.rxdata").read_bytes()
    base.check(base.sha(hotel_raw)==proofs[4]["rooms"]["budew"]["compiled_sha256"],
               "exact approved Hotel layers not already authenticated")
    reg=json.loads((RAIL/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    base.check(not any(row["id"]==7099 for row in reg.values()),"test Wild Area hall collides with registry")
    # A detached Wedgehurst template with Lab/Center/R02 doors already in
    # place; the inherited cold runner seeds its native Leon separately.
    tfile=profile/"g02-town-template.rxdata"
    raw={"city":added[tfile],"wedgehurst_hall":(hs/"wedgehurst.rxdata").read_bytes(),
         "wild_hall":(hs/"wild_area.rxdata").read_bytes(),"meetup":(ms/"meetup-candidate.rxdata").read_bytes(),
         "rolling":(xs/"rolling.rxdata").read_bytes(),"east":(xs/"east.rxdata").read_bytes(),
         "motostoke":(cs/"city-candidate.rxdata").read_bytes(),"motostoke_center":center,"motostoke_lobby":lobby,"motostoke_hotel":hotel_raw}
    atlas={
       "wedgehurst_hall":(hs/"wedgehurst-role.rxdata",hs/"wedgehurst-atlas.png"),
       "wild_hall":(hs/"wild_area-role.rxdata",hs/"wild_area-atlas.png"),
       "meetup":(ms/"meetup-role.rxdata",ms/"meetup-atlas.png"),
       "rolling":(xs/"rolling-role.rxdata",xs/"rolling-atlas.png"),
       "east":(xs/"east-role.rxdata",xs/"east-atlas.png"),
       "motostoke":(cs/"city-role.rxdata",cs/"city-atlas.png"),
       "motostoke_lobby":(lobby_png.with_name("lobby-role.rxdata"),lobby_png),
       "motostoke_hotel":(hotel_data/"budew-role.rxdata",hotel_data/"budew-atlas.png"),
    }
    refs={"city":catalog[base.loads(raw["city"]).attrs["@tileset_id"]],"motostoke_center":center_role}
    for role,(src,png) in atlas.items():
        refs[role]=base.loads(src.read_bytes())[1]
    contacts=compose(axial.r.lab,base.check,raw,refs,proofs[2],proofs[3],axial,OUTSIDE)
    for key,(a,b,eid,cap,stand,face,rev) in contacts.items():
        print("GALAR_G02_CONTACT",key,a,b,eid,cap,stand,face,rev,flush=True)
    authored=compile_events(sonia,base.check,pack.check_cell,raw,refs,contacts)
    bound=city_pages.make(sonia,pack.check_cell,base.check,authored,refs,
        lambda *args:room_builder.dry_visual_actor(lambda r,t:land_pack.flags(axial.r.lab,r,t),*args),
        "NPC_SWSH_Leon","BlueGalarMotostokeClerkQA")
    for role,new in bound.items():
        authored[role]=sonia.mount_only_pages(authored[role],new)
    contacts.update(city_pages.TRAVEL)
    hotel_bound=budew_mount.seal(sonia,pack.check_cell,base.check,
        lambda *args:room_builder.dry_visual_actor(lambda r,t:land_pack.flags(axial.r.lab,r,t),*args),
        authored,refs,hotel_plan,budew_mount.NURSE_ART)
    for role,new in hotel_bound.items():
        authored[role]=sonia.mount_only_pages(authored[role],new)
    contacts.update(budew_mount.HOTEL_TRAVEL)
    for name,body in {**hotel_plan.fallback_cast(),budew_mount.NURSE_ART:budew_mount.nurse_png()}.items():
        f=game/"Graphics/Characters"/(name+".png")
        base.check(f not in added and not f.exists(),"temporary Hotel cast collision "+name)
        added[f]=body
    clerk=game/"Graphics/Characters/BlueGalarMotostokeClerkQA.png"
    base.check(clerk not in added and not clerk.exists(),"temporary clerk graphic path already occupied")
    added[clerk]=city_pages.clerk_png()
    waypost=game/"Graphics"/"Characters"/(SIGN_SPRITE+".png")
    base.check(not waypost.exists() and waypost not in added,"QA waypost sprite path is occupied")
    added[waypost]=sign_png()
    added[tfile]=authored["city"]
    manifest["maps"]["town"]["sha256"]=base.sha(authored["city"])
    rail={"city":manifest["maps"]["town"].copy()}
    for role,(src,png) in atlas.items():
        mid=RAIL_IDS[role]
        stage=base.loads(authored[role])
        item=refs[role]
        id_=len(catalog)
        item.attrs["@id"]=id_
        stage.attrs["@tileset_id"]=id_
        path=game/"Graphics"/"Tilesets"/(item.attrs["@tileset_name"].decode()+".png")
        base.check(not path.exists() and path not in added and all(v is None or
                   v.attrs.get("@tileset_name")!=item.attrs["@tileset_name"] for v in catalog),
                   "rail role path already in the native catalog")
        added[path]=png.read_bytes()
        f=game/"Data"/f"Map{mid}.rxdata"
        added[f]=base.serialize(stage,extra_classes=sonia.RULES)
        rail[role]=dict(id=mid,size=[stage.attrs["@width"],stage.attrs["@height"]],sha256=base.sha(added[f]))
        rows[mid]=base.obj("RPG::MapInfo",name=("Galar QA "+role).encode(),parent_id=7001,
                          order=max(x.attrs["@order"] for x in rows.values())+1,expanded=False,scroll_x=0,scroll_y=0)
        catalog.append(item)
    c_path=game/"Data/Map7100.rxdata"
    room=base.loads(authored["motostoke_center"])
    base.check(room.attrs["@tileset_id"]==center_role.attrs["@id"],"share only the stock geometry role, not Wedgehurst events")
    added[c_path]=authored["motostoke_center"]
    rows[7100]=base.obj("RPG::MapInfo",name=b"Galar QA Motostoke Center",parent_id=7002,
                      order=max(x.attrs["@order"] for x in rows.values())+1,expanded=False,scroll_x=0,scroll_y=0)
    rail["motostoke_center"]=dict(id=7100,size=[28,17],sha256=base.sha(added[c_path]))
    landing=",".join(rail[k]["sha256"] for k in ("motostoke","motostoke_center","motostoke_lobby","motostoke_hotel"))
    added[profile/"g02-moto-cohort.sha"]=(base.sha(landing.encode())+"\n").encode()
    added[profile/"g02-moto-city.sha"]=(rail["motostoke"]["sha256"]+"\n").encode()
    changed[idx]=base.serialize(rows)
    changed[roles]=base.serialize(catalog)
    manifest["catalog_digest"]=base.sha(changed[roles])
    added[profile/"g02-manifest.sha"]=digest_manifest(manifest)
    lines=[[k,x["id"],*x["size"],x["sha256"]] for k,x in sorted(rail.items())]
    edges=[[k,eid,src,dst,*xy,*at,face,reverse] for k,(src,dst,eid,xy,at,face,reverse) in sorted(contacts.items())]
    land=";".join(",".join(map(str,v)) for v in edges if v[0] not in RAIL_CONTACTS)
    added[profile/"g02-land-contacts.txt"]=(land+"\n").encode()
    seal="galar:first-rail-wild-city-lift-budew-retry:v1\n"+"\n".join(",".join(map(str,v)) for v in lines+edges)
    added[profile/"g02-meetup-box-role.sha"]=(rail["meetup"]["sha256"]+"\n").encode()
    added[profile/"g02-rail-seal.sha"]=(base.sha(seal.encode())+"\n").encode()
    added[profile/"g02-rail-map.tsv"]=("\n".join("\t".join(map(str,v)) for v in lines)+"\n").encode()
    return changed,added,manifest

@contextmanager
def patch(game,profile,staged):
    with OLD_PATCH(game,profile,staged) as env:
        yield dict(env,BLUE_GALAR_G02_RAIL_FILE=base.sha((profile/"g02-rail-map.tsv").read_bytes()),
             BLUE_GALAR_G02_BUDEW_PROOF="1",
             BLUE_GALAR_G02_MOTO_COHORT=(profile/"g02-moto-cohort.sha").read_text(encoding="ascii").strip(),
             BLUE_GALAR_G02_MOTO_CITY=(profile/"g02-moto-city.sha").read_text(encoding="ascii").strip(),
             BLUE_GALAR_G02_MEETUP_BOX_ROLE=(profile/"g02-meetup-box-role.sha").read_text(encoding="ascii").strip(),
             BLUE_GALAR_G02_LAND_CONTACTS=(profile/"g02-land-contacts.txt").read_text(encoding="ascii").strip(),
             BLUE_GALAR_G02_RAIL_SEAL=(profile/"g02-rail-seal.sha").read_text(encoding="ascii").strip())

def assemble(path):
    raw=OLD_ASSEMBLE(path).decode("utf8")
    # The ordinary native Hop fight is not a fixed result; its authentic
    # experience can change the disposable party's highest level. Prove
    # the unchanged Journey formula, raw selection and actual battler
    # agree instead of assuming every legitimate lineage remains at Lv3.
    raw=z.once(raw,'    need(BlueCampaign.active? && scaled_level==3,"unexpected Journey wild level for the exact disposable party")',
        '    wild_party_max=party.reject(&:egg?).map(&:level).max || 1\n'
        '    wild_growth_cap=GameData::GrowthRate.max_level\n'
        '    expected_wild=[[wild_party_max*45/100,1].max,wild_growth_cap].min\n'
        '    need(BlueCampaign.active? && scaled_level==expected_wild,"Journey scaling departed from exact pinned 45 percent policy")')
    raw=z.once(raw,'    @g01zc_effective_level=proof.fetch(1).fetch(1)',
        '    @g01zc_effective_level=proof.fetch(1).fetch(1)\n'
        '    @g01zc_party_max=wild_party_max\n'
        '    @g01zc_growth_cap=wild_growth_cap')
    field=':#{@g01zc_effective_level},'
    slash=chr(92)
    raw=z.once(raw,field,field+slash+'"hidden_party_max'+slash+'":#{@g01zc_party_max},'
                +slash+'"hidden_growth_cap'+slash+'":#{@g01zc_growth_cap},')
    raw=z.once(raw,'g01zc-native-hidden-skwovet-stock-2-journey-3-and-escape',
                  'g01zc-native-hidden-skwovet-stock-2-journey-#{scaled_level}-and-escape')
    raw=z.once(raw,'staged.events.keys.sort==[7241,7243,7251]','staged.events.keys.sort==[7241,7243,7251,7300]')
    raw=z.once(raw,'    @seeded_station=tree(native)',"""
    rail=staged.events.fetch(7300)
    raise "wrong native railway frontage" unless [rail.id,rail.x,rail.y,rail.name]==
      [7300,14,40,"GALAR_FIRST_RAIL_TOWN_ENTRY"] &&
      rail.pages.first.list.map(&:code)==[111,201,0,412,0]
    native.events[7300]=rail
    late=RPG::Event::Page.new
    late.condition.self_switch_valid=true
    late.condition.self_switch_ch="A"
    late.trigger=0
    late.through=true
    late.list=[RPG::EventCommand.new(0,0,[])]
    e.pages.push(late)
    @seeded_station=tree(native)""")
    raw=z.once(raw,'                       7251=>[55,5,"GALAR_G01I_TO_ROUTE2",""],',
          '                       7251=>[55,5,"GALAR_G01I_TO_ROUTE2",""],7300=>[14,40,"GALAR_FIRST_RAIL_TOWN_ENTRY",""],')
    raw=z.once(raw,'      e && e.map_id==map.map_id && [e.x,e.y]==[x,y] && e.name==name &&',
        '      graphic="" if role==:town && id==BlueGalarG01R::STATION[:id] && BlueGalarG02NativeRail.forecourt_released?\n      e && e.map_id==map.map_id && [e.x,e.y]==[x,y] && e.name==name &&')
    raw=z.once(raw,'    BlueGalarG02NativeStory.open(c,@profile)',
        '    BlueGalarG02NativeStory.open(c,@profile)\n    BlueGalarG02NativeRail.setup(@profile)')
    raw=z.once(raw,'    need(c.stage==:arrived_wedgehurst && native_colors>4,"G02 crossing not authenticated/rendered")',
        '    need(c.stage==:arrived_wedgehurst && native_colors>4,"G02 crossing not authenticated/rendered")\n    BlueGalarG02NativeRail.prove_early_block')
    raw=z.once(raw,'    g02_center_and_magnolia(c)\n    g02_walk(16,46)',
        '    g02_center_and_magnolia(c)\n    g02_native_roundtrip_rail\n    g02_walk(16,46)')
    raw=z.once(raw,'\\\"hop_band_native\\\":#{@g02_hop_band_native==true},',
        '\\\"hop_band_native\\\":#{@g02_hop_band_native==true},\\\"first_rail_native\\\":#{@g02_first_rail_native==true},\\\"meetup_box_native\\\":#{@g02_meetup_box_native==true},\\\"motostoke_visit_native\\\":#{@g02_motostoke_visit_native==true},\\\"budew_loss_and_retry_native\\\":#{@g02_budew_loss_and_retry_native==true},')
    incumbent=(F/"galar_g02_native_route02_catalog.rb").read_text(encoding="utf8")
    raw=z.once(raw,incumbent,(F/"galar_g02_motostoke_combined_catalog.rb").read_text(encoding="utf8"))
    rail=(R/"scripts/regions/GalarFirstRailBudewRecovery.rb").read_text(encoding="utf8")
    rail=z.once(rail,'  PINS={}.freeze','  PINS=(ENV["BLUE_GALAR_G02_RAIL_SEAL"] ? {ENV.fetch("BLUE_GALAR_G02_RAIL_SEAL")=>ENV.fetch("BLUE_GALAR_G02_RAIL_SEAL")} : {}).freeze')
    rail=z.once(rail,'      require "digest"\n',"")
    rail=z.once(rail,'Digest::SHA256.hexdigest((["galar:first-rail-wild-city-lift-budew-retry:v1"]+maps+edges).join("\\n"))',
        'BlueGalarG01Y.sha256((["galar:first-rail-wild-city-lift-budew-retry:v1"]+maps+edges).join("\\n"))')
    box=(R/"scripts/regions/GalarMeetupBoxLink.rb").read_text(encoding="utf8")
    box=z.once(box,'  PINS={}.freeze','  PINS=(ENV["BLUE_GALAR_G02_MEETUP_BOX_ROLE"] ? {ENV.fetch("BLUE_GALAR_G02_MEETUP_BOX_ROLE")=>ENV.fetch("BLUE_GALAR_G02_MEETUP_BOX_ROLE")} : {}).freeze')
    visit=(MOTO_SRC/"scripts/regions/GalarMotostokeFirstVisit.rb").read_text(encoding="utf8")
    lift=(F/"galar_budew_blackout_compatible_lift.rb").read_text(encoding="utf8")
    nurse=(F/"galar_motostoke_local_nurse_qa.rb").read_text(encoding="utf8")
    hotel=(F/"galar_budew_first_night_native_qa.rb").read_text(encoding="utf8")
    nurse=z.once(nurse,"  PINS={}.freeze",'  PINS=(ENV["BLUE_GALAR_G02_MOTO_COHORT"] ? {ENV.fetch("BLUE_GALAR_G02_MOTO_COHORT")=>7100} : {}).freeze')
    hotel=z.once(hotel,"  PINS={}.freeze",'  PINS=(ENV["BLUE_GALAR_G02_MOTO_COHORT"] ? {ENV.fetch("BLUE_GALAR_G02_MOTO_COHORT")=>ENV.fetch("BLUE_GALAR_G02_MOTO_COHORT")} : {}).freeze')
    raw=z.once(raw,'    stop=System.uptime+(event_id==7292 ? 175 : 17)','    stop=System.uptime+([7292,7333,7334,7335].include?(event_id) ? 220 : 22)')
    raw=z.once(raw,'      wanted=[:EMBER,:TACKLE].map{|id|mon.moves.index{|move|move.id==id && move.pp>0}}.compact.first',
      '      wanted=(defined?(BlueGalarBudewNativeDriver) && BlueGalarBudewNativeDriver.mode) ? BlueGalarBudewNativeDriver.preferred_move(mon) : [:EMBER,:TACKLE].map{|id|mon.moves.index{|move|move.id==id && move.pp>0}}.compact.first')
    visit=z.once(visit,"  PINS={}.freeze",'  PINS=(ENV["BLUE_GALAR_G02_MOTO_COHORT"] ? {ENV.fetch("BLUE_GALAR_G02_MOTO_COHORT")=>ENV.fetch("BLUE_GALAR_G02_MOTO_COHORT")} : {}).freeze')
    lift=z.once(lift,"  PINS={}.freeze",'  PINS=(ENV["BLUE_GALAR_G02_MOTO_COHORT"] ? {ENV.fetch("BLUE_GALAR_G02_MOTO_COHORT")=>ENV.fetch("BLUE_GALAR_G02_MOTO_CITY")} : {}).freeze')
    return ("\n".join((raw,rail,box,visit,lift,nurse,hotel,(F/"galar_g02_budew_native_recovery.rb").read_text(encoding="utf8")))).encode()

def overlay(source):
    raw=OLD_OVERLAY(source)
    inserted="".join('        game/"PBS"/'+json.dumps(name)+':(ROOT/"approved_g02_motostoke_story/qa/mapid_lab/galar_motostoke_pbs"/'+json.dumps(name)+').read_bytes(),\n'
      for name in ("trainer_types_galar_motostoke.txt","trainers_galar_motostoke.txt","items_galar_motostoke.txt"))
    raw=z.once(raw,"    additions={\n","    additions={\n"+inserted)
    raw=z.once(raw,'proc.wait(timeout=550 if mode=="weald_continue"','proc.wait(timeout=1700 if mode=="weald_continue"')
    return z.once(raw,'"schema":"galar-g02-native-route02-hop-band-v1"',
       '"schema":"galar-g02-native-budew-real-blackout-return-v1","native_first_rail_and_meetup":True,"temporary_wild_station_map_id":7099,"motostoke_lower_native_roundtrip":True,"sonia_stock_box_link_once":True,"native_lift_roundtrip":True,"native_jersey_000_once":True,"native_leon_card_and_type_item_once":True,"hotel_active":True,"native_hotel_blackout_and_return":True,"native_hop_partner":True,"ceremony_active":False,"wild_encounters_enabled":False')

def native_resume(game,profile,compile_pid,warm_pid,exe,staged):
    src=inspect.getsource(early.OLD_NATIVE_RESUME)
    src=z.once(src,'r["hidden_effective_level"]==3',
        'type(r.get("hidden_party_max")) is int and type(r.get("hidden_growth_cap")) is int and '
        '1 <= r["hidden_party_max"] <= r["hidden_growth_cap"] and '
        'r["hidden_effective_level"]==min(max(r["hidden_party_max"]*45//100,1),r["hidden_growth_cap"])')
    src=z.once(src,'r["balls"]==proof["balls_before"]+5',
        'r.get("story_prefix_native") is True and r.get("hop_band_native") is True and r.get("first_rail_native") is True and r.get("meetup_box_native") is True and r.get("motostoke_visit_native") is True and r.get("budew_loss_and_retry_native") is True and r["balls"]==proof["balls_before"]+25')
    ns=dict(vars(z))
    exec(compile(src,"galar-same-owner-first-rail-roundtrip","exec"),ns)
    return ns["y_resume"](game,profile,compile_pid,warm_pid,exe,staged)

def main(argv):
    global archive,proofs
    base.checked_repo(RAIL,"dec73a9eb11d29200c350edaf74ad339c93a9557")
    base.checked_repo(LAND,"0471af51de9b6d127d259bf417d5fa8aa4f6d713")
    base.checked_repo(MOTO_SRC,"60f79c431dc77a896e97acd05e8f875fa416b15b")
    base.checked_repo(BUDEW_SRC,"06c2b497f00f5820bcf938ed3e6fad480f0772bd")
    folder=Path(os.environ["RUNNER_TEMP"])
    proofs=[json.loads((folder/k/"receipt.json").read_bytes()) for k in ("g02-rail-halls","g02-meetup-spot","g02-axewell-land","g02-motostoke-city","g02-motostoke-rooms")]
    prior=json.loads((folder/"g02-first-rail/blue-galar-g02-first-rail.json").read_bytes())
    base.check(prior.get("commit")=="9256a6c565e20b42c22f1e0cfc751a294130358b" and
        prior.get("native_first_rail_and_meetup") is True and prior.get("base_restored") is True and
        prior.get("installer") is False,"wrong native first rail prerequisite")
    lower=json.loads((folder/"g02-native-lower/blue-galar-g02-wild-corridor.json").read_bytes())
    base.check(lower.get("commit")=="1012ddf56d644a8f656df8832f5791482e204582" and
        lower.get("motostoke_lower_native_roundtrip") is True and lower.get("lift_opened") is False and
        lower.get("base_restored") is True and lower.get("installer") is False,"wrong prototype lower Motostoke predecessor")
    via=json.loads((folder/"g02-native-dry-sonia/blue-galar-g02-wild-corridor.json").read_bytes())
    base.check(via.get("commit")=="e818f2b8cb7ba4fd27fdf5ccd84bd0a2595a4a13" and via.get("sonia_stock_box_link_once") is True
        and via.get("motostoke_lower_native_roundtrip") is True and via.get("base_restored") is True and
        via.get("installer") is False,"genuine dry Sonia route not yet accepted")
    contract=json.loads((folder/"g02-motostoke-story/g02-motostoke-story-inputs.json").read_bytes())
    base.check(contract.get("rows")==7 and contract.get("leon_card")==1 and contract.get("native") is False
        and contract.get("installer") is False,"wrong dormant Motostoke catalog witness")
    for leaf,sha in contract["commit_sources"].items():
        path=MOTO_SRC/"qa/mapid_lab/galar_motostoke_pbs"/leaf
        base.check(path.parent.name=="galar_motostoke_pbs" and base.sha(path.read_bytes())==sha,"Motostoke native PBS source changed")
    visited=json.loads((folder/"g02-native-first-city/blue-galar-g02-motostoke-first-visit.json").read_bytes())
    base.check(visited.get("commit")=="7bb3c639b331a9eb9b4863921d6ef5f1c0bfc149" and visited.get("native_lift_roundtrip") is True and
        visited.get("native_jersey_000_once") is True and visited.get("base_restored") is True and
        visited.get("installer") is False,"exact native first city prerequisite missing")
    parked=json.loads((folder/"g02-budew-source/g02-budew-ceremony-source.json").read_bytes())
    base.check(parked.get("actor_count")==6 and parked.get("hotel_opened") is False and parked.get("installer") is False,
        "dormant hotel blueprint evidence missing")
    hop=json.loads((folder/"g02-hop-band/blue-galar-g02-route02-hop-band.json").read_bytes())
    base.check(hop.get("commit")=="c3fff687851cfe4e32f3d2a670d2d7d66a110472" and
          hop.get("native_hop_battle_and_star_band_exchange") is True and
          hop.get("base_restored") is True and hop.get("installer") is False,"wrong accepted Hop/Band witness")
    archive=Path(argv[4]).resolve(strict=True)
    early.extend,early.patch=extend,patch
    quest.assemble,quest.overlay,quest.native_resume,quest.MARKER=assemble,overlay,native_resume,MARKER
    quest.main(argv)

if __name__=="__main__":main(sys.argv[1:])
