"""Mount exact approved Wyndon pixels into two sealed role bands, scratch only."""
from collections import deque
from hashlib import sha256
import io,json,os,sys
from pathlib import Path
from PIL import Image
import galar_g02_wedgehurst_lab_stage as lab
import galar_post_ceremony_sealed_layouts as visual
from galar_g02_six_map_bundle import check_cell

META="22ec788b39e97101a9911d70b68f96723a0c5fba"
ART="334c16ca5a81397ef0a8a77cc8ed08664ada1ed28e896931a1831567635a9f3f"
SLUG="21-wyndon-v3"
W=76; H=60; CUT=30
SEAMS=(17,51)

def digest(raw):return sha256(raw).hexdigest()

def approved_road(pix,x,y,props):
    if (8<=x<=26 and 20<=y<=26 or 17<=x<=26 and 55<=y<=58 or 36<=x<=69 and y<=12
        or any(x*32+32>a and x*32<a+w and y*32+32>b and y*32<b+h for (a,b),(w,h) in props)):
        return False
    paved=bridge=water=0
    for j in range(4,32,6):
        for i in range(4,32,6):
            r,g,b,_=pix[32*x+i,32*y+j]
            paved+=156<=r<=212 and r-g>=26 and 93<=g<=154 and 89<=b<=146 and -12<=g-b<=30
            bridge+=125<=r<=210 and 75<=g<=151 and 40<=b<=124 and r-g>=26 and g-b>=14
            water+=b>=r+24 and g>=r+24 and r<120
    deck=14<=x<=18 and 34<=y<=42 or 47<=x<=51 and 40<=y<=51
    return water==0 and (paved>=20 or deck and bridge>=18)

def stage(art,seed,out):
    lab.need(os.getenv("GITHUB_ACTIONS")=="true" and not out.exists() and out.parent.is_dir()
             and not out.resolve().is_relative_to(lab.gon.ROOT),"scratch only")
    raw_meta=(art/(SLUG+".json")).read_bytes()
    raw_art=(art/(SLUG+".png")).read_bytes()
    meta=json.loads(raw_meta)
    reg=json.loads((Path(__file__).with_name("extended_registry.json")).read_bytes())["maps"]
    role=reg["galar:swsh:wyndon"]
    lab.need(lab.blob(raw_meta)==META and digest(raw_art)==ART and meta["dimensoes_grade"]==[W,H]
        and (role["owner"],role["id"],role["state"])==("galar",7010,"reserved"),"wrong approved town")
    im=Image.open(io.BytesIO(raw_art)).convert("RGBA")
    lab.need(im.size==(W*32,H*32) and im.getchannel("A").getextrema()==(255,255)
             and meta["geometria"]["encounter_grass_patches"]==0,"not the exact Galar town board")
    props=[(p["position"],p["size"]) for p in meta["geometria"]["placements"]]
    pix=im.load()
    signed={(x,y) for x in range(1,W-1) for y in range(1,H-1) if approved_road(pix,x,y,props)}
    lab.need(len(signed)==691 and approved_road(pix,27,59,props) and
             all((x,y) in signed for x in SEAMS for y in range(28,32)),"unconfirmed drawn road contact")
    lower={p for p in signed if p[1]>CUT}
    upper={p for p in signed if p[1]<CUT-1}
    inbound=lab.distances((27,58),lower)
    west=lab.distances((17,28),upper)
    east=lab.distances((51,28),upper)
    lab.need((len(inbound),inbound.get((17,31)),inbound.get((51,31)),
              west.get((17,27)),east.get((52,14)))==(448,37,57,1,15)
        and (52,14) not in west and (17,27) not in east,"town bridge witness failed")
    _,template,tables=lab.donor_interior(seed)
    out.mkdir()
    result={}
    for key,y0,cohort,contacts in [
      ("wyndon_upper",0,upper,[
        ((17,29),(17,28),2),((51,29),(51,28),2),((17,26),(17,27),8),((52,13),(52,14),8)]),
      ("wyndon_lower",CUT,lower,[
        ((17,30),(17,31),8),((51,30),(51,31),8),((27,59),(27,58),2)])
    ]:
        g=im.crop((0,32*y0,W*32,32*(y0+CUT)))
        caps={(x,y-y0) for (x,y),_,_ in contacts}
        floor={(x,y-y0) for x,y in cohort}-caps
        masks=[[15]*W for _ in range(CUT)]
        for x,y in floor:
            masks[y][x]=sum(bit for bit,dx,dy,_ in lab.DIRS if (x+dx,y+dy) not in floor)
        layers=visual.render_layers(g,floor,set(),W,CUT)
        body,ts,atlas=lab.layer.materialize(layers,masks,set(),template,tables,1,"QA_Galar06_"+key)
        attrs=lab.gon.loads(body).attrs
        dims,tiles=lab.gon.table_values(attrs["@data"])
        passage=lab.gon.table_values(ts.attrs["@passages"])[1]
        terrain=lab.gon.table_values(ts.attrs["@terrain_tags"])[1]
        lab.need(dims==(3,W,CUT,3) and not attrs["@events"] and not attrs["@encounter_list"] and
                 all((passage[t]&15)==masks[(i//W)%CUT][i%W] and terrain[t]!=10
                     for i,t in enumerate(tiles) if t),"sprite map altered collision or added an encounter")
        for (x,y),(u,v),f in contacts:
            check_cell(body,ts,(x,y-y0),(u,v-y0),f)
        (out/(key+".rxdata")).write_bytes(body)
        (out/(key+"-role.rxdata")).write_bytes(lab.gon.serialize([None,ts]))
        (out/(key+"-atlas.png")).write_bytes(lab.visual.png(atlas))
        result[key]={"candidate":digest(body),"mask":digest(bytes(i for row in masks for i in row)),
            "exact_pixels":digest(g.tobytes()),"logical_y_offset":y0,"contacts":contacts,"live_map_id":None}
    proof={"reserved_main_id":7010,"route10_outbound":[7020,[26,0],[26,1]],
           "wyndon_ports":[[[27,59],[27,58]],[[17,29],[17,30]],[[51,29],[51,30]]],
           "west_hotel_walk":38,"east_stadium_walk":72,
           "station_door_proven":False,"native":False,"installer":False,"roles":result}
    (out/"receipt.json").write_text(json.dumps(proof,sort_keys=True)+"\n",encoding="utf8")
    print("MAPID_GALAR_G06_WYNDON_APPROVED_BANDS_OK rooms=2 seams=2 hotel=true stadium=true station=false native=false")

if __name__=="__main__":
    stage(*map(Path,sys.argv[1:]))
