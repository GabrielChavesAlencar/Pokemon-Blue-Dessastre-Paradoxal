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



# Closed sets for the currently reviewed Windows candidates. A new project
# stage must explicitly extend this contract; matching a count is not enough.
PALDEA_OPENING_IDS = frozenset((8000, 8001, 8002, 8003, 8012, 8013, 8014,
                                8027, 8028, 8029, 8031, 8063, 8064))
PALDEA_EXTENSION_IDS = frozenset((8004, 8065, 8075))
KITAKAMI_EAST_IDS = frozenset((8073, 8074))
KITAKAMI_DEN_IDS = frozenset((8076, 8078))
KITAKAMI_THIRD_IDS = frozenset((8066, 8069))
KITAKAMI_CRYSTAL_IDS = frozenset((8080,))
KOFU_IDS = frozenset((8006, 8007, 8034))
WEST_IDS = frozenset((8018,))
ZERO_IDS = frozenset(range(8050,8057))
LEGENDS_IDS = frozenset((8023,8030,8036))


def paldea_layout(index):
    actual = frozenset(i for i in index if 8000 <= i < 9000)
    expanded = PALDEA_OPENING_IDS | PALDEA_EXTENSION_IDS
    if actual & ZERO_IDS:
        expected = (expanded | KITAKAMI_EAST_IDS | KITAKAMI_DEN_IDS |
                    KITAKAMI_THIRD_IDS | KITAKAMI_CRYSTAL_IDS | KOFU_IDS | WEST_IDS | LEGENDS_IDS | ZERO_IDS)
    elif actual & LEGENDS_IDS:
        expected = (expanded | KITAKAMI_EAST_IDS | KITAKAMI_DEN_IDS |
                    KITAKAMI_THIRD_IDS | KITAKAMI_CRYSTAL_IDS | KOFU_IDS | WEST_IDS | LEGENDS_IDS)
    elif actual & WEST_IDS:
        expected = (expanded | KITAKAMI_EAST_IDS | KITAKAMI_DEN_IDS |
                    KITAKAMI_THIRD_IDS | KITAKAMI_CRYSTAL_IDS | KOFU_IDS | WEST_IDS)
    elif actual & KOFU_IDS:
        expected = (expanded | KITAKAMI_EAST_IDS | KITAKAMI_DEN_IDS |
                    KITAKAMI_THIRD_IDS | KITAKAMI_CRYSTAL_IDS | KOFU_IDS)
    elif actual & KITAKAMI_CRYSTAL_IDS:
        expected = expanded | KITAKAMI_EAST_IDS | KITAKAMI_DEN_IDS | KITAKAMI_THIRD_IDS | KITAKAMI_CRYSTAL_IDS
    elif actual & KITAKAMI_THIRD_IDS:
        expected = expanded | KITAKAMI_EAST_IDS | KITAKAMI_DEN_IDS | KITAKAMI_THIRD_IDS
    elif actual & KITAKAMI_DEN_IDS:
        expected = expanded | KITAKAMI_EAST_IDS | KITAKAMI_DEN_IDS
    elif actual & KITAKAMI_EAST_IDS:
        expected = expanded | KITAKAMI_EAST_IDS
    else:
        expected = expanded if actual & PALDEA_EXTENSION_IDS else PALDEA_OPENING_IDS
    check(actual == expected,
          f"Paldea index: missing {sorted(expected - actual)}, "
          f"unexpected {sorted(actual - expected)}")
    return expected


def validate_provider_ids(module, subset, count, claimed, index, expected=None):
    registered = set(subset)
    check(len(subset) == len(registered) == count,
          f"{module}: expected {count} unique IDs, got {len(subset)} entries "
          f"and {len(registered)} unique IDs")
    if expected is not None:
        check(registered == expected,
              f"{module}: missing {sorted(expected - registered)}, "
              f"unexpected {sorted(registered - expected)}")
    if expected is not None:
        check(subset == sorted(subset), f"{module}: provider IDs are not sorted as required at boot")
    check(registered <= index, f"{module}: unindexed IDs {sorted(registered - index)}")
    check(not claimed & registered,
          f"{module}: duplicate provider ownership {sorted(claimed & registered)}")
    return registered


def validate_providers(root, read, index, tiles, paldea_ids):
    import re
    story, = [p for p in read("PluginScripts.rxdata") if p[0]==b"Blue Battle Presentation and Story"]
    source, = [zlib.decompress(p[-1]).decode("utf-8-sig") for p in story[2] if p[0]==b"RegionStart.rb"]
    plain = (root/"Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb").read_text(encoding="utf-8-sig")
    check(source.replace("\r\n","\n")==plain, "Source and compiled regional providers diverged")
    ids = set()
    index_ids = set(index)
    for module, count, expected in (
        ("BlueMapIDRegionalPrologue", 991, None),
        ("BlueWindowsPaldeaPrologue", len(paldea_ids), paldea_ids),
        ("BlueWindowsPocoKanto", 3, None),
    ):
        lists = re.findall(r"^module "+module+r"\s+IDS = (\[[0-9, ]+\])", source, re.M)
        check(len(lists) == 1, f"{module}: missing or ambiguous provider declaration")
        subset = json.loads(lists[0])
        ids.update(validate_provider_ids(module, subset, count, ids, index_ids, expected))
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
    exact_paldea_ids = paldea_layout(index)
    expanded = exact_paldea_ids != PALDEA_OPENING_IDS
    expected_count = 1015 + len(exact_paldea_ids - PALDEA_OPENING_IDS)
    check(set(index)==files and len(files)==expected_count,
          f"Index mismatch: missing files {sorted(set(index) - files)[:12]}, "
          f"orphan files {sorted(files - set(index))[:12]}, total {len(files)}")
    maps={i:read(f"Map{i:03}.rxdata").attrs for i in (365,372,381,653,654,655,8031,8063,8064)}
    def transfers(mid):
        return {tuple(c.attrs["@parameters"][1:4]) for e in maps[mid]["@events"].values()
                for p in e.attrs["@pages"] for c in p.attrs["@list"] if c.attrs["@code"]==201}
    for mid, targets in {372:[(381,6,18)],381:[(372,11,36)],653:[(655,4,7),(654,11,3),(654,1,3)],
                         654:[(653,26,21),(653,33,21)],655:[(653,16,21)],8031:[(8064,27,59)],
                         8064:[(8031,18,13),(8063,1,30)],8063:[(8064,41,21),(8063,46,17),(8063,15,16)]}.items():
        check(set(targets)<=transfers(mid),f"Transfer missing {mid}")
    if expanded:
        for mid in (8014,8004,8065,8075):
            maps[mid]=read(f"Map{mid}.rxdata").attrs
        check((8004,1,29) in transfers(8014) and (8014,60,18) in transfers(8004),"Artazon gates")
        check(len(maps[8004]["@events"])==14,"Artazon trial")
        for source,dest in [(8063,8065),(8065,8063),(8065,8075),(8075,8065)]:
            check(any(t[0]==dest for t in transfers(source)),f"Kitakami gate {source}")
    if KITAKAMI_EAST_IDS <= exact_paldea_ids:
        for mid in (8073,8074):
            maps[mid] = read(f"Map{mid}.rxdata").attrs
        for source,dest in ((8063,8074),(8074,8063),(8074,8073),(8073,8074)):
            check(any(target[0] == dest for target in transfers(source)),
                  f"Eastern Kitakami gate {source} to {dest}")
        label = text(maps[8073]["@events"][2].attrs["@name"])
        check(label == "Paldea: Second sign: Kitakami Hall [QA]", "Eastern Kitakami second sign")
    if KITAKAMI_DEN_IDS <= exact_paldea_ids:
        for mid in (8076,8078):
            maps[mid] = read(f"Map{mid}.rxdata").attrs
        for owner,land in ((8073,(8076,105,73)),(8076,(8073,1,3)),
                           (8076,(8078,10,13)),(8078,(8076,95,49))):
            check(land in transfers(owner), f"Dreaded Den reciprocal transfer {owner} to {land}")
        for mid,eid,name in ((8076,2,"Paldea: Kieran at the Dreaded Den approach [QA]"),
                             (8078,2,"Paldea: Search the Dreaded Den [QA]")):
            check(text(maps[mid]["@events"][eid].attrs["@name"]) == name,
                  f"Dreaded Den event {mid}/{eid}")

    if KITAKAMI_THIRD_IDS <= exact_paldea_ids:
        for mid in KITAKAMI_THIRD_IDS:
            maps[mid] = read(f"Map{mid}.rxdata").attrs
        for mid,eid,xy,label,kind,dest in (
            (8065,3,(1,22),"Apple Hills toward Wistful Fields","to_fields",(8066,58,95,4)),
            (8066,1,(59,95),"Wistful Fields toward Apple Hills","from_fields",(8065,2,22,6)),
            (8066,2,(22,4),"Wistful Fields toward Paradise Barrens","to_paradise",(8069,15,58,8)),
            (8069,1,(15,59),"Paradise Barrens toward Wistful Fields","from_paradise",(8066,22,5,2)),
            (8069,2,(32,30),"Kieran at the final Kitakami sign","kieran",None),
            (8069,3,(34,31),"Third sign: Paradise Barrens","photo",None),
        ):
            e=maps[mid]["@events"][eid].attrs
            check((e["@x"],e["@y"])==xy and text(e["@name"])==f"Paldea: {label} [QA]",f"Third board owner: {mid}/{eid}")
            p, = e["@pages"]
            page=p.attrs
            check(page["@trigger"]==0 and not page["@through"],f"Third board event type: {mid}/{eid}")
            commands=[(c.attrs["@code"],c.attrs["@indent"],c.attrs["@parameters"]) for c in page["@list"]]
            if dest:
                guard=f"PaldeaKitakamiFinalSign.pass?(@event_id,get_character(0),:{kind})".encode()
                check(commands==[(111,0,[12,guard]),(201,1,[0,*dest,0]),(412,0,[]),(0,0,[])],f"Wrong guard or transfer: {mid}/{eid}")
                to,x,y,_=dest
                target=maps[to]
                check(0<=x<target["@width"] and 0<=y<target["@height"] and
                      table(target["@data"])[y*target["@width"]+x]==385,f"Unsafe third board landing: {mid}/{eid}")
            else:
                call="battle_here(@event_id,get_character(0))" if kind=="kieran" else "story(@event_id,get_character(0),:photo)"
                check(commands==[(355,0,[f"PaldeaKitakamiFinalSign.{call}".encode()]),(0,0,[])],f"Wrong challenge script: {mid}/{eid}")
        for mid,eid,kind in ((8063,9,"family"),(8063,10,"carmine"),(8073,4,"booth"),(8073,5,"red"),(8073,6,"green"),(8073,7,"blue"),(8073,8,"orange"),(8073,9,"ogerpon")):
            p,=maps[mid]["@events"][eid].attrs["@pages"]
            c=p.attrs["@list"][0].attrs
            check(c["@code"]==355 and c["@parameters"]==[f"PaldeaKitakamiFestival.scene(@event_id,get_character(0),:{kind})".encode()],f"Lost prior Festival actor: {kind}")
        regional=(root/"Data/MapIDRegional.rb").read_bytes()
        check(sha((root/"Data/MapInfos.rxdata").read_bytes()).encode() in regional and f"(expansion ? {expected_count} : 1015)".encode() in regional,"Wrong Windows index receipt")
        story=(root/"Data/MapIDSchoolTrip.rb").read_bytes()
        check(story.count(b"module PaldeaKitakamiFinalSign")==1 and
              (b"module PaldeaKitakamiCrystal" in story)==(KITAKAMI_CRYSTAL_IDS <= exact_paldea_ids) and b"module PaldeaBlueberryOpening" not in story,"Improper Kitakami story ownership")

    if KITAKAMI_CRYSTAL_IDS <= exact_paldea_ids:
        maps[8080] = read("Map8080.rxdata").attrs
        for mid,eid,xy,label,kind,dest in (
            (8076,4,(62,52),"Oni Mountain path to Crystal Pool","go",(8080,12,3,2)),
            (8080,1,(12,2),"Crystal Pool path back to Oni Mountain","return",(8076,62,51,8)),
            (8080,2,(16,6),"Carmine waits at Crystal Pool","carmine",None),
            (8080,3,(15,7),"Place where Milotic left the Crystal Cluster","collect",None),
        ):
            e=maps[mid]["@events"][eid].attrs
            check((e["@x"],e["@y"])==xy and text(e["@name"])==f"Paldea: {label} [QA]",f"Crystal Pool owner: {mid}/{eid}")
            p,=e["@pages"];page=p.attrs
            check(page["@trigger"]==0 and not page["@through"],f"Crystal Pool semantics: {mid}/{eid}")
            cmds=[(c.attrs["@code"],c.attrs["@indent"],c.attrs["@parameters"]) for c in page["@list"]]
            if dest:
                guard=f"PaldeaKitakamiCrystal.pass?(@event_id,get_character(0),:{kind})".encode()
                check(cmds==[(111,0,[12,guard]),(201,1,[0,*dest,0]),(412,0,[]),(0,0,[])],f"Crystal Pool guard/transfer: {mid}/{eid}")
                to,x,y,_=dest
                dest_map=maps[to]
                check(0<=x<dest_map["@width"] and 0<=y<dest_map["@height"] and
                      table(dest_map["@data"])[y*dest_map["@width"]+x]==385,f"Crystal Pool landing: {mid}/{eid}")
            else:
                fun={"carmine":"on_carmine(@event_id,get_character(0))","collect":"on_scene(@event_id,get_character(0),:collect)"}[kind]
                check(cmds==[(355,0,[f"PaldeaKitakamiCrystal.{fun}".encode()]),(0,0,[])],f"Crystal Pool storyline: {mid}/{eid}")
        check(table(maps[8080]["@data"]).count(385)==59 and not maps[8080]["@encounter_list"],"Crystal Pool altered shoreline or encounters")
        story=(root/"Data/MapIDSchoolTrip.rb").read_bytes()
        chain=(b"module PaldeaKitakamiCrystal",b"module PaldeaKitakamiRevival",b"module PaldeaKitakamiMasks")
        check(story.count(chain[0])==1,"Crystal Pool story ordering")
        if chain[2] in story:
            check(all(story.count(k)==1 for k in chain) and [story.index(k) for k in chain]==sorted(story.index(k) for k in chain),"Mask hunt story ordering")
            for mid,eid,x,y,sx,sy,kind in (
                (8076,5,96,51,96,50,"raid"),(8078,3,11,8,11,9,"ogerpon"),
                (8063,11,10,15,10,16,"clue_water"),(8063,12,11,17,12,17,"clue_west"),
                (8063,13,21,18,20,18,"clue_peak"),(8069,4,18,17,18,18,"okidogi"),
                (8066,3,19,101,18,101,"munkidori"),(8076,6,106,66,107,66,"flee"),
                (8076,7,112,61,113,61,"fezandipiti")):
                m=maps[mid]; ev=m["@events"][eid].attrs
                check((ev["@x"],ev["@y"])==(x,y) and table(m["@data"])[sy*m["@width"]+sx]==385,"Mask hunt position/stance")
                p,=ev["@pages"]; a=p.attrs
                calls=[(c.attrs["@code"],c.attrs["@parameters"]) for c in a["@list"]]
                s=text(a["@graphic"].attrs["@character_name"])
                check(calls==[(355,[f"PaldeaKitakamiMasks.on_act(@event_id,get_character(0),:{kind})".encode()]),(0,[])] and (root/"Graphics/Characters"/(s+".png")).is_file() and not a["@through"] and a["@trigger"]==0,"Mask hunt actor")
        if b"module PaldeaKitakamiEnding" in story:
            keys=(b"module PaldeaKitakamiMasks",b"module PaldeaKitakamiEnding")
            check(all(story.count(x)==1 for x in keys) and story.index(keys[0])<story.index(keys[1]),"Teal ending module order")
            for mid,eid,x,y,sx,sy,kind in ((8063,14,18,16,18,17,"apology"),(8076,8,94,50,95,50,"kieran"),(8075,5,12,11,13,11,"carmine")):
                m=maps[mid]; ev=m["@events"][eid].attrs
                check((ev["@x"],ev["@y"])==(x,y) and table(m["@data"])[sy*m["@width"]+sx]==385,"Finale position/stance")
                p,=ev["@pages"]; a=p.attrs
                calls=[(c.attrs["@code"],c.attrs["@parameters"]) for c in a["@list"]]
                s=text(a["@graphic"].attrs["@character_name"])
                check(calls==[(355,[f"PaldeaKitakamiEnding.on_actor(@event_id,get_character(0),:{kind})".encode()]),(0,[])] and (root/"Graphics/Characters"/(s+".png")).is_file() and not a["@through"] and a["@trigger"]==0,"Teal ending actor")
            check(story.count(b"PaldeaKitakamiEnding.on_ogerpon(id,event)")==1 and story.count(b"PaldeaKitakamiEnding.on_actor(id,event,:farewell)")==1,"Teal ending dispatch")
    if KOFU_IDS <= exact_paldea_ids:
        plan = json.loads(Path(__file__).with_name("campaign").joinpath("kofu.json").read_bytes())
        from scripts.mapid_windows.campaign.cove import audit_cove, SCRIPT, LINE, LOADER
        pair = (root / SCRIPT).exists()
        from scripts.mapid_windows.campaign.series import verify_history, profile
        west = WEST_IDS <= exact_paldea_ids
        if west:
            check(pair,"West requires the cove module")
            from scripts.mapid_windows.campaign.west import verify_paths
            route = {mid:read(f"Map{mid}.rxdata") for mid in (8003,8018,8006,8034,8007)}
            check(verify_paths(route, tiles)==[81,116,54,35,96,45],"Western routes")
        updated = verify_history(root, profile(root))
        check(("legends" in profile(root)) == (LEGENDS_IDS <= exact_paldea_ids), "Legends provider")
        check(("zero" in profile(root)) == (ZERO_IDS <= exact_paldea_ids), "Zero provider")
        if "legends" in profile(root):
            from scripts.mapid_windows.campaign.series import manifest
            trialmaps={mid:read(f"Map{mid}.rxdata").attrs for mid in (8018,8023,8028,8030,8036)}
            for q,step,mid,eid,label,x,y,sx,sy in manifest("legends")["events"]:
                mapdata=trialmaps[mid]
                obj=mapdata["@events"][eid].attrs
                check((text(obj["@name"]),obj["@x"],obj["@y"])==(label,x,y),"Legends actor")
                check(table(mapdata["@data"])[sy*mapdata["@width"]+sx]==385,"Legends stance")
                if step in ("meal","den_out"):
                    start={8018:(128,20),8023:(124,20),8036:(100,20)}[mid]
                elif mid==8036 and step!="coast_launch":
                    start=(40,32)
                else:
                    start={8018:(100,62),8023:(48,37),8028:(25,1),8030:(10,19),8036:(27,47)}[mid]
                check(walk({mid:mapdata},tiles,(mid,*start),(mid,sx,sy),False) is not None,
                      f"Blocked Legends actor {q}/{step}")
            check(table(tiles[trialmaps[8036]["@tileset_id"]].attrs["@terrain_tags"])[386]==7,
                  "Lake water lost")
        if "asado" in profile(root):
            desert=route[8034].attrs
            check(desert["@tileset_id"]==265 and set(desert["@events"])==set(range(1,8)), "Asado owners")
            check(table(desert["@data"]).count(386)==37 and
                  table(tiles[265].attrs["@terrain_tags"])[386]==241,"Asado terrain")
        if pair:
            audit_cove(root,extended=west)
        for name, hashes in plan["files"].items():
            if name in updated:
                continue
            if pair and name == LOADER:
                check(sha((root/name).read_bytes()[:-len(LINE)]) == hashes["after"], "Base loader changed")
                continue
            check(sha((root/name).read_bytes()) == hashes["after"], "Kofu overlay mismatch " + name)
        for mid, entry in plan["maps"].items():
            m = read(f"Map{mid}.rxdata").attrs
            check(m["@tileset_id"] == entry["slot"], "Kofu tileset binding")
            maps[int(mid)] = m
        for key, (pos, title, guard, warp, script) in plan["events"].items():
            mid, eid = map(int, key.split("/"))
            ev = maps[mid]["@events"][eid].attrs
            check([ev["@x"],ev["@y"]] == pos and text(ev["@name"]) == f"Paldea: {title} [QA]",
                  "Kofu actor " + key)
            if warp:
                check(tuple(warp[:3]) in transfers(mid), "Kofu transfer " + key)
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
    return dict(indexed=len(index),resources=validate_providers(root,read,index,tiles,exact_paldea_ids),counts=dict(Counter(i//1000 for i in index)),ground_steps=distances,
                kanto_tracks=len(cues),unova_tracks=7,verified_receipts=2)


if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
