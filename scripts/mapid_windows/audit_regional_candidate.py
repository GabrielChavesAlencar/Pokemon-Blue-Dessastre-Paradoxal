"""Audit actual staged MapID data. This is not a Game.exe playthrough."""
from collections import deque, Counter
import json
from pathlib import Path
import struct
import sys
import zlib
from scripts.mapid_windows.celadon_windows import CUES, check, sha, loads, text


def table(t):
    return struct.unpack_from("<%dH"%((len(t.data)-20)//2),t.data,20)


def walk(maps, tiles, start, goal, cut):
    # Static ground checks on foot, no Surf, no bridge mode, first event page.
    blocked = set()
    floors = {}
    for mid,m in maps.items():
        w,h = m["@width"],m["@height"]
        role = tiles[m["@tileset_id"]].attrs
        floors[mid] = (w,h,table(m["@data"]),*(table(role[k]) for k in
                        ("@passages","@priorities","@terrain_tags")))
        for e in m["@events"].values():
            a = e.attrs
            page = a["@pages"][0].attrs
            label = text(a["@name"])
            if cut and label=="Cut Tree":
                continue
            if not page["@through"] and (page["@graphic"].attrs["@character_name"] or label.startswith("Sign")):
                blocked.add((mid,a["@x"],a["@y"]))

    def passable(p,bit):
        mid,x,y = p
        w,h,grid,passages,priorities,tags = floors[mid]
        if not 0<=x<w or not 0<=y<h or p in blocked:
            return False
        for layer in (2,1,0):
            t = grid[(layer*h+y)*w+x]
            if t==0 or tags[t] in (13,15):
                continue
            if passages[t]&bit:
                return False
            if not priorities[t]:
                return True
        return True

    queue = deque([(start,0)])
    seen = {start}
    while queue:
        p,n = queue.popleft()
        if p==goal:
            return n
        mid,x,y=p
        for dx,dy,b,r in ((0,1,1,8),(-1,0,2,4),(1,0,4,2),(0,-1,8,1)):
            v=(mid,x+dx,y+dy)
            if v==(372,-1,y):
                v=(653,53,y)
            elif v==(653,54,y):
                v=(372,0,y)
            if v not in seen and passable(p,b) and passable(v,r):
                seen.add(v)
                queue.append((v,n+1))
    return None



def validate_providers(root, read, index, tiles):
    import re
    story, = [p for p in read("PluginScripts.rxdata") if p[0]==b"Blue Battle Presentation and Story"]
    source, = [zlib.decompress(p[-1]).decode("utf-8-sig") for p in story[2] if p[0]==b"RegionStart.rb"]
    plain = (root/"Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb").read_text(encoding="utf-8-sig")
    check(source.replace("\r\n","\n")==plain, "Source and compiled regional providers diverged")
    ids = set()
    for module, count in (("BlueMapIDRegionalPrologue",991),("BlueWindowsPaldeaPrologue",13),
                          ("BlueWindowsPocoKanto",3)):
        subset = json.loads(re.search(r"module "+module+r"\s+IDS = (\[[0-9, ]+\])",source)[1])
        check(len(subset)==len(set(subset))==count and not ids.intersection(subset),module)
        ids.update(subset)
    check(set(index)-ids=={653,654,655,6010,6027,7000,7001,7011}, "Prologue coverage")
    catalog, = re.findall(r"^BLUE_WINDOWS_POCO_KANTO_CATALOG = (.+)\.freeze$",source,re.M)
    _,teams,encounters = json.loads(catalog.replace("=>",":"))
    check(len(teams)==20 and len({(m,e) for *_,events in teams for m,e,_ in events})==22,"Trainer catalog")
    for mid in ("365","369","650"):
        for method in ("LandDay","LandNight"):
            pool = encounters[mid][method]
            check(pool["chance"]>0 and sum(r[0] for r in pool["vals"])==100 and
                  all(0<lo<=hi<=100 and w>0 for w,_,lo,hi in pool["vals"]),mid+method)
    names = set()
    for folder in ("Graphics/Tilesets","Graphics/Autotiles","Audio/BGM"):
        for f in (root/folder).rglob("*"):
            if f.is_file():
                names.add(f.relative_to(root).as_posix().casefold())
                names.add(f.relative_to(root).with_suffix("").as_posix().casefold())
    refs = set()
    for i in index:
        m = read(f"Map{i:03}.rxdata").attrs
        tile = tiles[m["@tileset_id"]].attrs
        name = text(tile["@tileset_name"])
        if 8000 <= i < 9000:
            check(name==f"PaldeaApprovedGeometry{i}",f"Paldea terrain {i}")
        refs.add("Graphics/Tilesets/"+name)
        refs.update("Graphics/Autotiles/"+text(v) for v in tile["@autotile_names"] if v)
        bgm = text(m["@bgm"].attrs["@name"])
        if bgm:
            refs.add("Audio/BGM/"+bgm)
    missing = sorted(r for r in refs if r.replace("\\","/").casefold() not in names)
    check(not missing, f"Unresolved map resources: {missing[:20]}")
    return len(refs)


def audit(root):
    def read(path):
        return loads((root/"Data"/path).read_bytes())
    index=read("MapInfos.rxdata")
    tiles=read("Tilesets.rxdata")
    files={int(p.stem[3:]) for p in (root/"Data").glob("Map[0-9]*.rxdata")}
    check(set(index)==files and len(files)==1015,"Index mismatch")
    maps={i:read(f"Map{i:03}.rxdata").attrs for i in (365,372,381,653,654,655,8031,8063,8064)}
    def transfers(mid):
        return {tuple(c.attrs["@parameters"][1:4]) for e in maps[mid]["@events"].values()
                for p in e.attrs["@pages"] for c in p.attrs["@list"] if c.attrs["@code"]==201}
    for mid, targets in {372:[(381,6,18)],381:[(372,11,36)],653:[(655,4,7),(654,11,3),(654,1,3)],
                         654:[(653,26,21),(653,33,21)],655:[(653,16,21)],8031:[(8064,27,59)],
                         8064:[(8031,18,13),(8063,1,30)],8063:[(8064,41,21),(8063,46,17),(8063,15,16)]}.items():
        check(set(targets)<=transfers(mid),f"Transfer missing {mid}")
    cons=read("map_connections.dat")
    check([372,b"W",0,653,b"E",0] in cons and [352,b"S",0,650,b"N",0] in cons,"Connection")
    labels=[text(e.attrs["@name"]) for e in maps[365]["@events"].values()]
    check(labels.count("Cut Tree")==2 and sum("Sight(" in s for s in labels)==13 and
          sum(s.startswith("HiddenItem ") for s in labels)==3, "Route 8")
    city,door=(372,48,17),(653,16,21)
    distances=[walk(maps,tiles,a,b,True) for a,b in ((city,door),(door,city),
                ((655,4,7),(655,4,3)),((655,4,3),(655,4,7)))]
    check(all(distances),f"Cut path: {distances}")
    check(walk(maps,tiles,city,door,False) is None,"Cut bypass")
    cues={**CUES,350:34,351:34,352:38,365:32,369:32,650:48,**dict.fromkeys(range(358,365),39)}
    tracks={}
    for line in (root/"Data/blue-kanto-music.txt").read_text(encoding="utf8").splitlines():
        row=line.split("\t")
        if row[0]=="MAP":
            tracks[int(row[1])]=row[2]
    for i,num in cues.items():
        check(tracks[i].startswith(f"Kanto/1-{num:02}.") and (root/"Audio/BGM"/tracks[i]).is_file(),str(i))
    for i,n in enumerate([106,106,106,110,113,117,119],4000):
        m=read(f"Map{i}.rxdata").attrs
        check(m["@autoplay_bgm"] and m["@bgm"].attrs["@name"]==f"Blue_BW1_{n:03}".encode(),str(i))
    main=next(zlib.decompress(r[-1]) for r in read("Scripts.rxdata") if r[1]==b"Main")
    order = (b"BlueWindowsPocoKanto.install!", b'load "Data/MapIDWorld.rb"', b'"PreviewLateInit.rb"',
             b'"UnovaNativeLateInit.rb"', b'load "Data/MapIDRegional.rb"', b"MapIDLoading.close")
    check(all(main.count(marker)==1 for marker in order) and
          [main.index(key) for key in order] == sorted(main.index(key) for key in order),
          "Incorrect Windows region boot order")
    check(b"mapid-probe.rb" not in main and b"LOG_PATH =" not in main, "Test harness present")
    for path in ("MapIDWorld.rb","MapIDLoading.rb"):
        check((root/"Data"/path).read_bytes()==Path(__file__).with_name(path).read_bytes(),path)
    for name in ("blue-windows-unova-native-receipt.json","blue-windows-poco-preview-receipt.json"):
        raw=(root/"Data"/name).read_bytes()
        check(sha(raw).encode().hex().encode() in main, "Invalid boot seal "+name)
        for key,pin in json.loads(raw).items():
            check(sha((root/key).read_bytes())==pin,key)
    return dict(indexed=len(index),resources=validate_providers(root,read,index,tiles),counts=dict(Counter(i//1000 for i in index)),ground_steps=distances,
                kanto_tracks=len(cues),unova_tracks=7,verified_receipts=2)


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
