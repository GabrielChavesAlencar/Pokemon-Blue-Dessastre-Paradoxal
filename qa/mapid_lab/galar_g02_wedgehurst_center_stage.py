"""Wedgehurst Center V1 reconstruction in scratch, with no MapID allocation.

The approved flattened PNG is used only as a comparator and to locate exact
original donor props. Native tiles come from separately authored layers below.
This stage never edits a game, activates the chapter or assigns doors.
"""
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw
import galar_g02_wedgehurst_lab_stage as lab

W, H = 28, 17
ROLE_NAME = "QA_Galar_WedgehurstCenter_Unassigned"
SIZE = (W*32,H*32)
CENTER_CLOSED = ((9,3),(9,4),(9,5))
ANCHOR_STEPS = {"ponto_tutorial_hop":5,"frente_cura":8,"frente_rotomi":11,
                "frente_serviços_esquerda":17,"frente_mercado_direita":16}


def layers(meta, atlas, ref):
    base=Image.new("RGBA",SIZE,"#18262c")
    d=ImageDraw.Draw(base)
    d.rectangle((0,0,895,517),fill="#542c31")
    d.rectangle((32,12,863,515),fill="#bb7575")
    d.rectangle((32,18,863,91),fill="#985159")
    d.rectangle((32,80,863,91),fill="#6e383c")
    d.rectangle((32,96,863,101),fill="#542c31")
    for x in (4,869):
        d.rectangle((x,21,x+17,506),fill="#794245")
        d.rectangle((x+2,22,x+11,505),fill="#985159")
        d.rectangle((x+12,22,x+15,505),fill="#6e383c")
    d.rectangle((32,102,863,511),fill="#a67353")
    d.rectangle((34,102,861,105),fill="#cf9d6c")
    for n in range(38):
        # Three staggered 2px-aligned plank rows occupy each 32px tile row.
        y=108+32*(n//3)+(0,10,22)[n%3]
        if y>511:break
        edge=min(511,y+7)
        d.rectangle((32,y,863,edge),fill="#cf9d6c")
        d.rectangle((32,y,863,min(edge,y+1)),fill="#e0b184")
        if n%3==1 and y+3<=edge:
            for x in range(36+(n//3%4)*6,863,38):
                d.rectangle((x,y+2,min(863,x+5),y+3),fill="#bf905d")
        offset=16+((10-2*n)%24)
        for x in range(offset,864,98):
            for seam in (x,x+22,x+44):
                if 32<=seam<=862:
                    d.rectangle((seam,y,seam+1,edge),fill="#a67353")

    furnishings=Image.new("RGBA",SIZE)
    d=ImageDraw.Draw(furnishings)
    d.rectangle((336,208,579,511),fill="#ad5753",outline="#794245",width=2)
    d.rectangle((344,210,569,503),fill="#b96c63")
    d.ellipse((378,250,535,407),outline="#cc8983",width=2)
    d.arc((380,252,533,405),180,359,fill="#ad5753",width=2)
    d.rectangle((381,326,532,331),fill="#ad5753")
    d.ellipse((446,316,468,340),fill="#ad5753")
    for x in range(344,569,15):
        d.line((x,500,x+4,505),fill="#cc8983",width=2)
    d.rectangle((414,496,513,523),fill="#715850",outline="#4a484d",width=2)
    d.rectangle((418,500,508,519),fill="#947265")
    for x in range(420,507,15):
        d.line((x,502,x+4,518),fill="#ae9175",width=2)
    d.rectangle((410,525,516,537),fill="#542c31")
    for left,right in ((78,265),(650,827)):
        d.rectangle((left,40,right,78),fill="#356390",outline="#342f35",width=3)
        d.rectangle((left+5,44,right-4,47),fill="#92aabd")
        for y in (50,56,62):
            for i,x in enumerate(range(left+8,right-10,10)):
                d.line((x,y,x+2+(i+y)%4,y),fill="#a8d5de",width=1+(i%3==0))

    def cabinet(x0,y0,x1,y1,roof,front,shadow,edges):
        d.polygon(((x0,y0+7),(x0+8,y0),(x1,y0),(x1+6,y0+10),
                   (x1+6,y1-7),(x1,y1),(x0,y1)),fill=shadow)
        d.rectangle((x0+3,y0+11,x1-1,y1-4),fill=front)
        d.polygon(((x0+2,y0+8),(x0+9,y0+3),(x1-3,y0+3),(x1,y0+8)),fill=roof)
        for x in range(x0+27,x1-5,28):
            d.line((x,y0+12,x,y1-4),fill=edges,width=3)
    d.rectangle((330,30,615,208),fill="#54443e")
    d.polygon(((331,39),(340,31),(610,31),(615,39),(615,155),(330,155)),fill="#ca736d")
    d.rectangle((340,40,604,151),fill="#509fb0")
    d.rectangle((340,40,604,107),fill="#589db2")
    for y in range(46,105,14):
        for x in range(351,603,13):
            d.point((x,y),fill="#8bc2c8")
    d.ellipse((436,31,505,88),fill="#e6ddc7",outline="#884652",width=2)
    d.pieslice((437,32,504,86),180,359,fill="#c46666")
    d.rectangle((438,56,502,61),fill="#a65044")
    d.ellipse((461,49,480,67),fill="#e6ddc7",outline="#884652",width=2)
    cabinet(330,149,610,209,"#a65044","#843e46","#54443e","#693241")
    cabinet(73,141,290,216,"#975f49","#b48861","#54443e","#785c50")
    cabinet(629,144,825,219,"#567b9e","#436087","#54443e","#34466c")
    d.rectangle((276,217,334,288),fill="#bb7575",outline="#54443e",width=2)
    d.rectangle((82,240,113,282),fill="#54443e")
    d.rectangle((86,244,109,278),fill="#dfddc5")
    d.ellipse((89,251,106,268),fill="#56887a")

    props=Image.new("RGBA",SIZE)
    ref_pixels=np.asarray(ref)
    evidence={}
    for i,p in enumerate(meta["native_atlas_props"],1):
        sprite=atlas.crop(tuple(p["crop_rgba"]))
        rgba=np.asarray(sprite)
        opaque=rgba[:,:,3]==255
        lab.need(bool(opaque.any()),"empty authentic donor prop")
        ox,oy=(round(c*32) for c in p["position_tiles"])
        best=None
        for x in range(ox-3,ox+4):
            for y in range(oy-3,oy+4):
                view=ref_pixels[y:y+sprite.height,x:x+sprite.width]
                if view.shape!=rgba.shape:continue
                hits=int(np.count_nonzero(np.all(view[opaque]==rgba[opaque],axis=1)))
                candidate=(hits,-abs(x-ox)-abs(y-oy),x,y)
                if best is None or candidate>best:best=candidate
        lab.need(best is not None,"prop lies outside the approved Center")
        hits,_,x,y=best
        props.alpha_composite(sprite,(x,y))
        evidence[str(i)]={"name":p["sprite"],"xy":[x,y],"matched":hits,"opaque":int(opaque.sum())}
    return [base,furnishings,props],evidence


def stage(outside, inside, archive, out):
    lab.registry()
    meta,ref=lab.verified_interior(inside,lab.CENTER_PIN)
    flags,distance,anchors=lab.survey(meta,lab.CENTER_DOOR,closed=CENTER_CLOSED)
    lab.need(len(distance)==230 and anchors==ANCHOR_STEPS,"approved Center walk geometry changed")
    cap,arrival=lab.CENTER_DOOR
    lab.need(flags[cap[1]][cap[0]]==15 and flags[arrival[1]][arrival[0]]&1,
             "a same-tile exit was accidentally enabled")
    lab.exact_town(outside,archive)
    atlas,template,tables=lab.donor_interior(archive)
    planes,props=layers(meta,atlas,ref)
    lab.need(len(props)==11 and all(v["matched"]>0 for v in props.values()),
             "one or more props had no exact donor witness")
    raw,role,palette=lab.layer.materialize(planes,flags,set(),template,tables,1,ROLE_NAME)
    m=lab.gon.loads(raw)
    dimensions,ids=lab.gon.table_values(m.attrs["@data"])
    masks=lab.gon.table_values(role.attrs["@passages"])[1]
    terrain=lab.gon.table_values(role.attrs["@terrain_tags"])[1]
    lab.need(dimensions==(3,W,H,3) and all(ids[:W*H]) and
             m.attrs["@events"]=={} and m.attrs["@encounter_list"]==[] and
             all((masks[t]&15)==flags[(i//W)%H][i%W] and terrain[t]==0
                 for i,t in enumerate(ids) if t),"Center candidate did not preserve native masks")
    assembled=lab.layer.assemble(planes)
    delta=np.abs(np.asarray(assembled,dtype=np.int16)[:,:,:3]-np.asarray(ref,dtype=np.int16)[:,:,:3])
    mismatch=int(np.count_nonzero(np.any(delta!=0,axis=2)))
    mae=round(float(np.mean(delta)),4)
    lab.need(mismatch<421351,"approved-palette reauthoring did not improve the first 468168-pixel baseline")
    lab.need(not out.exists() and out.parent.is_dir() and not out.resolve().is_relative_to(lab.gon.ROOT),
             "need fresh runner-owned staging directory")
    out.mkdir()
    # A numberless scratch payload cannot be installed by the MapID launcher.
    (out/"center-candidate.rxdata").write_bytes(raw)
    (out/"candidate-role.rxdata").write_bytes(lab.gon.serialize([None,role]))
    (out/"candidate-atlas.png").write_bytes(lab.visual.png(palette))
    report={"schema":"galar-g02-wedgehurst-center-layer-v1","map_id":None,
            "size_tiles":[W,H],"walkable":len(distance),"anchors":anchors,
            "town_threshold":lab.TOWN_DOORS["center"],"center_threshold":cap,"center_arrival":arrival,
            "approved_source_sha256":lab.CENTER_PIN[2],"verified_atlas":lab.ATLAS_SHA,
            "render_sha256":lab.sha(assembled.tobytes()),"different_pixels_from_approved":mismatch,"mean_rgb_error":mae,
            "native_template_sha256":lab.sha(raw),"props":props,"visual_identity_accepted":False,
            "runtime":False,"events":0,"warps":0,"native_game":False,"installer":False}
    (out/"receipt.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("MAPID_GALAR_G02_WEDGEHURST_CENTER_LAYER_STAGE_OK map_id=none walk=230 "
          f"render_diff={mismatch} mean_rgb_error={mae} props=11 events=0 native_game=false installer=false")


if __name__=="__main__":
    if len(sys.argv)!=5:raise SystemExit("usage: center-stage EXTERIOR_REF INTERIOR_REF DONOR_RAR NEW_QA_SCRATCH")
    stage(*map(Path,sys.argv[1:]))
