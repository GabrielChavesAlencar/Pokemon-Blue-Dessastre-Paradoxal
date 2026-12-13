"""Scratch-only first Motostoke City room/Action blueprint.

Temporary IDs require on-run audit of registry, MapInfos, Data, metadata
and existing transfer pages. The center uses a Galar prefab only for QA.
"""
ROOMS={"center":(7100,(28,17)),"lobby":(7101,(26,18))}
CITY=7002
# src,dst,eid,cap,stand,face,reverse. No tunnel/mission or taxi at this stage.
TRAVEL={
  "city_center":("motostoke","motostoke_center",7320,(48,52),(48,53),8,"center_city"),
  "center_city":("motostoke_center","motostoke",7321,(14,16),(14,15),2,"city_center"),
  "city_lobby":("motostoke","motostoke_lobby",7322,(64,12),(64,13),8,"lobby_city"),
  "lobby_city":("motostoke_lobby","motostoke",7323,(12,17),(12,16),2,"city_lobby"),
}
STORY={
  "center_sonia":("motostoke_center",7324,(14,9),(14,10),8,"trainer_BLUE_GALAR_SONIA_QA"),
  "lobby_registrar":("motostoke_lobby",7327,(18,6),(18,7),8,None),
}
LIFT={
  "ascent":(7325,(55,21),(55,22),8,(55,16),8,None),
  "descent":(7326,(55,17),(55,16),2,(55,22),2,None),
}
WAYS={2:8,4:6,6:4,8:2}
def story_page(p,eid,at,name,k,graphic):
    return p.action(eid,*at,name,[
        p.cmd(355,0,("BlueGalarMotostokeFirstVisit.active&.play(:%s,self)"%k).encode()),
        p.cmd(0,0)],graphic)
def lift_page(p,eid,at,role,to,looking,graphic):
    root="BlueGalarMotostokeLift.active"
    if role=="ascent":
        # First visit with a valid card receives the starter-tuned stock gift;
        # pressing Action again invokes the actual stock map transfer.
        f=("v=BlueGalarMotostokeFirstVisit.active; if v && v.lift_entitled?($PokemonGlobal); "+
           root+".authorize!(:ascent,self); else; v&.play(:lower_leon,self); false; end")
    else:
        f=root+" && "+root+".authorize!(:descent,self)"
    return p.action(eid,*at,"GALAR_MOTOSTOKE_LIFT_"+role.upper(),[
        p.cmd(111,0,12,f.encode()),p.cmd(201,1,0,CITY,*to,looking,0),
        p.cmd(0,1),p.cmd(412,0),p.cmd(0,0)],graphic)
def make(p,probe,check,raw,roles,contact_flags,leon_sprite,registrar_sprite):
    maps={"motostoke":CITY,"motostoke_center":ROOMS["center"][0],"motostoke_lobby":ROOMS["lobby"][0]}
    need={k:{} for k in maps}
    for key,(src,dst,e,cap,stand,face,reverse) in TRAVEL.items():
        probe(raw[src],roles[src],cap,stand,face)
        target=TRAVEL[reverse]
        condition=("BlueGalarFirstRailJourney.active && BlueGalarFirstRailJourney.active.authorize!(:%s,self)"%key)
        need[src][e]=p.action(e,*cap,"GALAR_FIRST_MOTOSTOKE_"+key.upper(),[
           p.cmd(111,0,12,condition.encode()),p.cmd(201,1,0,maps[dst],*target[4],WAYS[target[5]],0),
           p.cmd(0,1),p.cmd(412,0),p.cmd(0,0)])
    for key,(role,e,at,stand,face,name) in STORY.items():
        # Visible native actors, not empty Action pages on a walkable tile.
        check(contact_flags(raw[role],roles[role],at,stand,face),"new actor stand or hitbox obstructed")
        need[role][e]=story_page(p,e,at,"GALAR_MOTOSTOKE_"+key.upper(),key,name or registrar_sprite)
    for key,(e,cap,stand,face,to,looking,_) in LIFT.items():
        probe(raw["motostoke"],roles["motostoke"],cap,stand,face)
        need["motostoke"][e]=lift_page(p,e,cap,key,to,looking,leon_sprite if key=="ascent" else "")
    return need

def clerk_png():
    from PIL import Image, ImageDraw
    from io import BytesIO
    art=Image.new("RGBA",(128,128))
    for facing in range(4):
        for step in range(4):
            cell=Image.new("RGBA",(32,32))
            d=ImageDraw.Draw(cell)
            sway=(0,-1,0,1)[step]
            d.ellipse((8,27,23,30),fill=(25,36,45,95))
            d.rectangle((10+sway,24,14+sway,29),fill="#31364a",outline="#1d2333")
            d.rectangle((17-sway,24,21-sway,29),fill="#31364a",outline="#1d2333")
            d.polygon([(9,15),(22,15),(25,24),(6,24)],fill="#516073",outline="#273545")
            d.polygon([(13,15),(18,15),(16,21)],fill="#ece6d4")
            d.line((16,18,17,23),fill="#d6943d",width=2)
            d.rounded_rectangle((9,5,22,16),radius=4,fill="#d1a181",outline="#554345")
            d.polygon([(7,8),(9,4),(21,4),(25,8),(24,10),(8,10)],fill="#595a7e",outline="#303644")
            d.line((12,7,20,7),fill="#b7a065",width=2)
            if facing!=3:
                for dot in ((12,13),(18,13)) if facing==0 else (((12,13),) if facing==1 else ((18,13),)):
                    d.point(dot,fill="#4b3941")
            art.paste(cell,(step*32,facing*32))
    buf=BytesIO();art.save(buf,format="PNG")
    return buf.getvalue()
