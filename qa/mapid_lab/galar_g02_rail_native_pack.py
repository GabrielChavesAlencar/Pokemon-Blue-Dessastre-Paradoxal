"""Prospective rail cohort compiler, to be used only by hosted Windows QA."""
from pathlib import Path
import json

# JSON/receipt helpers are injected by the exact running G02 host.
RAIL_IDS={"city":7001,"wedgehurst_hall":7023,"wild_hall":7099,"meetup":7038}
RAIL_CONTACTS={
 "town_entry":("city","wedgehurst_hall",7300,(14,40),(14,41),8,"town_exit"),
 "town_exit":("wedgehurst_hall","city",7301,(14,16),(14,15),2,"town_entry"),
 "ride_out":("wedgehurst_hall","wild_hall",7302,(11,5),(11,6),8,"ride_back"),
 "ride_back":("wild_hall","wedgehurst_hall",7303,(10,5),(10,6),8,"ride_out"),
 "trail_exit":("wild_hall","meetup",7304,(13,16),(13,15),2,"trail_entry"),
 "trail_entry":("meetup","wild_hall",7305,(14,12),(13,12),6,"trail_exit")
}
OPP={2:8,4:6,6:4,8:2}

def audit(ids,game,rows,load,check):
    for k,mid in ids.items():
        if k=="city":continue
        check(mid not in rows and not (game/"Data"/f"Map{mid:03}.rxdata").exists(),"rail ID collides with exact native target")
    # Both stable reservations remain in source. The unnumbered Wild Area
    # board uses 7099 only after checking the actual QA candidate, not an
    # installer allocation or the active production MapID namespace.
    for f in (game/"Data").glob("Map[0-9]*.rxdata"):
        for e in load(f.read_bytes()).attrs["@events"].values():
            for page in e.attrs["@pages"]:
                for cmd in page.attrs["@list"]:
                    args=cmd.attrs["@parameters"]
                    check(not (cmd.attrs["@code"]==201 and len(args)>1 and args[0]==0 and args[1] in (7023,7038,7099)),
                          "legacy fixed transfer already targets a staged railway peer "+f.name)
    import re
    for f in ((game/"PBS"/name) for name in ("map_metadata.txt","map_connections.txt")):
        if f.is_file():
            check(not re.search(r"(?<!\d)7099(?!\d)",f.read_text(encoding="utf-8-sig")), "Wild Area QA ID overlaps native metadata")

def compile_events(pages,check,probe,raw,catalog):
    new={k:{} for k in raw}
    for key,(src,dst,event,xy,at,face,reverse) in RAIL_CONTACTS.items():
        probe(raw[src],catalog[src],xy,at,face)
        a=RAIL_CONTACTS[reverse]
        result=[0,RAIL_IDS[dst],*a[4],OPP[a[5]],0]
        root="defined?(BlueGalarFirstRailJourney) && BlueGalarFirstRailJourney.active"
        permit="%s && BlueGalarFirstRailJourney.active.authorize!(:%s,self)"%(root,key)
        if key in ("ride_out","ride_back"):
            prompt={"ride_out":"Embarcar para a Wild Area?", "ride_back":"Voltar para Wedgehurst?"}[key]
            permit+=" { pbConfirmMessage(%s.dup) }"%json.dumps(prompt,ensure_ascii=False)
        name="GALAR_FIRST_RAIL_"+key.upper()
        new[src][event]=pages.action(event,*xy,name,[
            pages.cmd(111,0,12,permit.encode()),pages.cmd(201,1,*result),
            pages.cmd(0,1),pages.cmd(412,0),pages.cmd(0,0)])
    return {k:pages.mount_only_pages(raw[k],new[k]) for k in raw}
