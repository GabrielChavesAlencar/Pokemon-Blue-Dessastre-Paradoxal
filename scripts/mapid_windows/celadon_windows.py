"""Generate a delta for the reviewed Windows 1010-map candidate. No live writes."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts/regions"))
from scripts.mapid_windows.poco_kanto_west_candidate import replace_comp
from scripts.regions.stage import serialize
from server.ruby_marshal import loads, text

PINS = {
    "MapInfos.rxdata": "6eede7b80894ad294ac3b939d5f4cdd5d27354c19da31b218dbb8210dff114b6",
    "Scripts.rxdata": "4e8724bbcf116db99e5aba45bc4f1d9d89a499633cc755557a6e9cedc8edf62f",
    "PluginScripts.rxdata": "8c51061d400f7c3dade77778e2afe019ebc93ba99bfb956c9e82328de7ed8568",
    "map_connections.dat": "0ec48a7bd63558885134c9bc95da336564738733238f85cc39b2d5559b562bef",
    "blue-kanto-music.txt": "6080e860aed3380819f226bcf71660132638965a5957f3e19a5e6c451560b2bc",
    "Tilesets.rxdata": "82c6fd5bfb0ff61d75b12307dffe753c539d8d98781a4dd9b60de9737860a434",
    "Map651.rxdata": "ffc4dbe507b425b90ac4b83c338e6aa77e12e7a0f60c7c2684e56be4c3d15dd4",
    "Map652.rxdata": "7ca33eb82c55ed7060133028613c40b3e9bbd2edd82c59e85c117cdb6de4bd90",
    "Map372.rxdata": "05ad51087c6294b981918fea11a79ac2f84c12d6f145044a6d4e0e2d0627a813",
    "Map381.rxdata": "e90db39579f3539ec9becfb2552be899fe05bbf2b20f232f759a7998ed0afc0f",
    "items.dat": "77d907016a0aae6bb89653d5d1bff8e99e1565fdd319e0e535745b636c81d5d6",
    "map_metadata.dat": "9a78ccd5bb5f447d559a136b1d76d1f900048d19bc01be05bf8a0f1c0793aeff",
}
PLAN = "eb55e3f64059d96ca3ab08e312b663b43e6862f95730255cc375a394df12947d"
RESULT = "59b05872279c8049933af7d63d8809da9c3999920e3fd12452817ea34f6f616c"
ROUTE = "Data/blue-kanto-route16/"
IDS = {653, 654, 655}
CUES = {74:40, 75:40, 372:40, 373:21, **dict.fromkeys(range(374,381),21),
        381:25, 598:40, 599:40, 651:15, 652:40, 653:32, 654:15, 655:40}


def check(flag, message):
    if not flag:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verified(path, digest):
    check(not path.is_symlink(), str(path))
    raw = path.read_bytes()
    check(sha(raw) == digest, f"Unverified input: {path}")
    return raw


def patch_main(source):
    marker = "    # MAPID_PHYSICAL_RELEASE_PROVIDERS_BOUND"
    check(source.count(marker) == 1, "Unexpected Windows Main")
    early = "    BlueWindowsPocoKanto.install!"
    check(source.count(early)==1 and source.index(early)<source.index('"PreviewLateInit.rb"')<source.index(marker),
          "Unexpected preview initialization order")
    source = source.replace(early, early + '\n    load "Data/MapIDWorld.rb"')
    source = source.replace(marker, marker + '\n    load "Data/MapIDRegional.rb"\n    MapIDLoading.close')
    for step, token in enumerate(('PluginManager.runPlugins', 'Game.initialize', 'BlueWindowsPaldeaPrologue.install_visuals!',
                                  '"PreviewLateInit.rb"', '"UnovaNativeLateInit.rb"',
                                  'load "Data/blue-mapid-hoenn-physical-provider.rb"', 'load "Data/MapIDRegional.rb"')):
        check(source.count(token)==1, "Unexpected loading stage "+token)
        offset = source.rfind("\n",0,source.index(token))+1
        prefix = '    load "Data/MapIDLoading.rb"\n' if step==0 else ''
        source = source[:offset] + prefix + f"    MapIDLoading.show({step})\n" + source[offset:]
    return source


def compose(base, package):
    data = base / "Data"
    win = {k: verified(data/k, v) for k,v in PINS.items()}
    plan = json.loads(verified(package/"release-celadon-only-plan.json", PLAN))
    report = verified(package/"release-celadon-only-device-result.txt", RESULT)
    root = package / "release-celadon-only-20261215"

    def donor(rel):
        check(("/"+rel+": OK").encode() in report, f"Missing production receipt: {rel}")
        return verified(root/rel, plan["after"][rel])

    old = loads(win["MapInfos.rxdata"])
    new = loads(donor(ROUTE+"MapNames.rxdata"))
    metadata = loads(win["map_metadata.dat"])
    check(set(new) == IDS and not IDS.intersection(old.keys() | metadata.keys()), "MapID collision")
    check(len(old) == 1010 and text(old[372].attrs["@name"]) == "Celadon City", "Wrong city")
    check(all(m.attrs["@parent_id"] in old.keys() | IDS | {0} for m in new.values()), "Bad parent")
    tiles = loads(win["Tilesets.rxdata"])
    ref = loads(verified(package/"native-read/Tilesets.rxdata", plan["preconditions"]["Data/Tilesets.rxdata"]))
    out = {}
    for mid, dims in [(653,(54,49,28)), (654,(35,21,29)), (655,(20,15,29))]:
        name = f"Data/Map{mid}.rxdata"
        check(not (base/name).exists(), "Orphan map on disk")
        raw = donor(name)
        obj = loads(raw).attrs
        check(tuple(obj[k] for k in ("@width","@height","@tileset_id")) == dims, name)
        idx = dims[2]
        check(tiles[idx] == ref[idx], f"Palette {idx} differs")
        image = text(tiles[idx].attrs["@tileset_name"]) + ".png"
        check((base/"Graphics/Tilesets"/image).is_file(), image)
        out[name] = raw
    for name in plan["after"]:
        if name.startswith("Graphics/Characters/BlueKantoR16_"):
            out[name] = donor(name)
    out[ROUTE+"Fly.rb"] = donor(ROUTE+"Fly.rb")
    merged = {**old, **new}
    graph = loads(win["map_connections.dat"])
    check([372,b"E",0,369,b"W",0] in graph, "Missing Route 7")
    check(not any(IDS.intersection([a,d]) or (a,b)==(372,b"W") or (d,e)==(372,b"W")
                  for a,b,c,d,e,f in graph), "Route 16 edge occupied")
    graph.append([372,b"W",0,653,b"E",0])
    for name, obj in [("MapInfos.rxdata",merged), ("map_connections.dat",graph)]:
        raw = serialize(obj)
        check(loads(raw) == obj, name)
        out["Data/"+name] = raw
    songs = json.loads((ROOT/"data/kanto-music.json").read_bytes())["files"]
    music = win["blue-kanto-music.txt"].decode("utf-8").splitlines()
    for track in set(CUES.values()) | {27}:
        row = next(s for s in songs if s["number"] == track)
        song = (base/row["game_path"]).read_bytes()
        check(hashlib.sha1(b"blob %d\0" % len(song)+song).hexdigest()==row["git_blob_sha"], row["game_path"])
    for mid, track in CUES.items():
        check(mid in merged and (mid in IDS or (data/f"Map{mid:03d}.rxdata").exists()), str(mid))
        line = next((i for i,s in enumerate(music) if s.startswith(f"SCOPE\t{mid}\t")),None)
        if line is None:
            music.insert(1, f"SCOPE\t{mid}\tKANTO_WEST_{mid}\t0")
        else:
            music[line] = music[line].rsplit("\t",1)[0]+"\t0"
        if not any(s.startswith(f"MAP\t{mid}\t") for s in music):
            path = next(s["game_path"] for s in songs if s["number"]==track)
            music.append(f"MAP\t{mid}\t{path.removeprefix('Audio/BGM/')}\t85\t100")
    # FRLG Route12_FishingHouse and Route16_House use MUS_CELADON.
    # The two NorthEntrance_1F maps use MUS_PEWTER. Keep original events.
    from scripts.mapid_windows.poco_kanto_west_stage import EVENT_CLASSES
    for mid in range(651,656):
        key = f"Map{mid}.rxdata"
        raw = win[key] if mid < 653 else out["Data/"+key]
        model = loads(raw)
        audio = next(s["game_path"] for s in songs if s["number"] == CUES[mid])
        model.attrs["@bgm"].attrs["@name"] = audio.removeprefix("Audio/BGM/").removesuffix(".mp3").encode()
        out["Data/"+key] = serialize(model,EVENT_CLASSES)
        check(loads(out["Data/"+key]) == model, "Audio round trip")
    out["Data/blue-kanto-music.txt"] = ("\n".join(music)+"\n").encode()
    out["Data/Scripts.rxdata"] = replace_comp(win["Scripts.rxdata"], b"Main", patch_main)
    out["Data/MapIDLoading.rb"] = (HERE/"MapIDLoading.rb").read_bytes()
    out["Data/MapIDWorld.rb"] = (HERE/"MapIDWorld.rb").read_bytes()
    out["Data/MapIDRegional.rb"] = (HERE/"MapIDRegional.rb").read_bytes()
    for name, raw in out.items():
        if name[5:] not in PINS:
            check(not (base/name).exists() or (base/name).read_bytes()==raw, f"Occupied: {name}")
    return out
