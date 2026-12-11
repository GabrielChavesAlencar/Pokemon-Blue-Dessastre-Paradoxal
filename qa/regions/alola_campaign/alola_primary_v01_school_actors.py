"""Place School NPCs, field items and native grass candidates without altering the approved art."""
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, masks, need
from alola_route01_primary_home import CLASSES
from server.ruby_marshal import loads
from stage import serialize

K,F="AlolaV01KukuiKanto","AlolaV01LillieKanto"
BALL="AlolaV01ItemBallKanto"
YARD={
    4:("Kukui e Emily",(27,24),(26,24),K,"welcome"),
    5:("Hiromi",(30,17),(29,17),F,"battle"),
    6:("Joey",(3,22),(3,23),K,"battle"),
    7:("Joseph",(15,21),(15,22),K,"battle"),
    8:("Aviso da diretoria",(20,19),(20,20),F,"announce"),
}
INSIDE={
    5:("Mia",(18,6),(18,7),F,"battle"),
    6:("Emily",(13,23),(13,24),F,"battle"),
}
# Near the appropriate landmark in the approved redraw. Hidden pickups are invisible Action events.
PICKUPS={
    101:("POKEBALL",(28,25),(27,25),True),
    102:("POTION",(28,15),(27,15),False),
    103:("POTION",(22,16),(23,16),False),
    104:("GREATBALL",(14,19),(14,20),True),
    105:("ANTIDOTE",(3,24),(4,24),False),
    106:("PARALYZEHEAL",(4,14),(3,14),False),
}

def add_student_content(yard_bytes,room_bytes,outside,inside):
    yard,room=loads(yard_bytes),loads(room_bytes)
    old_maps=[layout(m) for m in (yard,room)]
    need(old_maps[0][:2]==(36,29) and old_maps[1][:2]==(34,30),"wrong approved School dimensions")
    orig=[dict(m.attrs["@events"]) for m in (yard,room)]
    fy,fr=dry(yard,outside),dry(room,inside)
    old=set((e.attrs["@x"],e.attrs["@y"]) for e in orig[0].values())
    oldr=set((e.attrs["@x"],e.attrs["@y"]) for e in orig[1].values())
    pxy=[p for _,p,_,_ in PICKUPS.values()]
    yxy=[p for _,p,_,_,_ in YARD.values()]
    rxy=[p for _,p,_,_,_ in INSIDE.values()]
    ys=[p for _,_,p,_,_ in YARD.values()]+[p for _,_,p,_ in PICKUPS.values()]
    rs=[p for _,_,p,_,_ in INSIDE.values()]
    all_y=set(pxy+yxy)
    need(len(all_y)==len(pxy+yxy) and not (all_y&old) and all_y<=fy and not (set(rxy)&oldr) and
         set(rxy)<=fr and len(set(rxy))==len(rxy),"invalid or overlapping School actor position")
    fy_open=fy-old-all_y
    fr_open=fr-oldr-set(rxy)
    need(set(ys)<=connected((26,27),fy_open) and rs[0] in connected((4,10),fr_open) and
         rs[1] in connected((26,23),fr_open),"School actors or pickups have no approach")
    def actors(rows):
        return {i:ev(i,"Alola V01: "+name,p,[command(355,f"BlueAlolaV01School.{proc}".encode("ascii")),
                           command(0)],sprite) for i,(name,p,_,sprite,proc) in rows.items()}
    rollout=actors(YARD)
    for i,(item,p,_,hidden) in PICKUPS.items():
        e=ev(i,"Alola V01: Escola "+item,p,[
            command(111,12,b"BlueAlolaV01School.welcomed?"),
            command(111,12,f"pbItemBall(:{item})".encode("ascii"),indent=1),
            command(123,b"A",0,indent=2),command(412,indent=1),command(412),command(0),
        ],K if hidden else BALL,repeats=False)
        if hidden:
            e.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
        rollout[i]=e
    add_new(yard,rollout)
    add_new(room,actors(INSIDE))
    seen=set()
    w,h,l=old_maps[0]
    for x,y in fy:
        z=next((l[i][x+w*y] for i in (2,1,0) if l[i][x+w*y]),0)
        if z and masks(outside,"@terrain_tags",z)==2:
            seen.add((x,y))
    need(len(seen)==50 and all(2<=x<=5 and 11<=y<=24 for x,y in seen),"School grass geometry changed")
    reserved=sorted(seen & all_y)
    active=sorted(seen-all_y)
    result=[serialize(m,extra_classes=CLASSES) for m in (yard,room)]
    for b,m,og in zip(result,old_maps,orig,strict=True):
        r=loads(b)
        need(layout(r)==m and all(r.attrs["@events"][i]==e for i,e in og.items()),
             "School story overwrote approved geometry or door events")
    return result,(active,reserved)
