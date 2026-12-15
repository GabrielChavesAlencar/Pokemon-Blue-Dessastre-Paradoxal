"""Join the first school-trip artifact to the actual Academy, not a QA save."""
from zipfile import ZipFile
import json
from scripts.mapid_windows.celadon_windows import check, verified, sha, loads, serialize, replace_comp
from scripts.mapid_windows.poco_kanto_west_stage import EVENT_CLASSES

ARTIFACT = "a30f7d03eaa46d213fab7d746ae5e2fd6569d34aa188b1aa6eb6fa470bb6d192"
ACADEMY = "18d7a020f90a30a93d4d8c8f299564000adc059ccce25a6158d5280e72e115d3"
IDS = (8063,8064)


def attach(base, files, artifact):
    verified(artifact,ARTIFACT)
    index_path = "Data/MapInfos.rxdata"
    tiles_path = "Data/Tilesets.rxdata"
    school_path = "Data/Map8031.rxdata"
    index = loads(files[index_path])
    tiles = loads(files[tiles_path])
    metadata = loads((base/"Data/map_metadata.dat").read_bytes())
    check(not set(IDS).intersection(index.keys() | metadata.keys()), "Kitakami owner conflict")
    school = loads(verified(base/school_path,ACADEMY))
    with ZipFile(artifact) as z:
        manifest = json.loads(z.read("manifest.json"))["files"]

        def read(name):
            raw = z.read(name)
            check(sha(raw)==manifest[name], name)
            return raw

        def add_image(name):
            image = read(name)
            if (base/name).exists():
                check((base/name).read_bytes()==image, "Graphic conflict "+name)
            files[name] = image

        incoming = loads(read(school_path))
        event = incoming.attrs["@events"].pop(14)
        incoming.attrs["@tileset_id"] = school.attrs["@tileset_id"]
        check(incoming == school and event.attrs["@name"] == b"Paldea: Briar at the Academy [QA]",
              "Unexpected Academy change")
        school.attrs["@events"][14] = event
        files[school_path] = serialize(school,EVENT_CLASSES)
        check(loads(files[school_path]) == school, "Academy round trip")
        names, roles = loads(read(index_path)), loads(read(tiles_path))
        raster = read("raster.rb").decode("utf8")
        lines = []
        for i in IDS:
            name = f"Data/Map{i}.rxdata"
            check(not (base/name).exists(),name)
            map_data = loads(read(name))
            row = roles[map_data.attrs["@tileset_id"]]
            atlas = f"PaldeaApprovedGeometry{i}"
            check(row.attrs["@tileset_name"] == atlas.encode() and
                  not any(t and t.attrs["@tileset_name"] == atlas.encode() for t in tiles),atlas)
            slot = len(tiles)
            map_data.attrs["@tileset_id"] = row.attrs["@id"] = slot
            tiles.append(row)
            files[name] = serialize(map_data,EVENT_CLASSES)
            check(loads(files[name]) == map_data, "Kitakami round trip")
            index[i] = names[i]
            check(index[i].attrs["@parent_id"]==0, "Unexpected parent")
            index[i].attrs["@order"] = max(v.attrs["@order"] for v in index.values())+1
            add_image("Graphics/Tilesets/"+atlas+".png")
            line = next(s for s in raster.splitlines() if s.startswith(str(i)+"=>"))
            grid = json.loads(line.split("=>",1)[1].rstrip(","))
            check(grid[:2]==[map_data.attrs["@width"],map_data.attrs["@height"]], "Raster mismatch")
            lines.append(line)
            for j in range(len(grid[2])):
                add_image(f"Graphics/Pictures/PaldeaApproved{i}/{j:03}.png")
        for actor in ("PaldeaQABriar","PaldeaQAKieran","PaldeaQAMossuiCaretaker","trainer_PALDEA_QA_CARMINE"):
            add_image("Graphics/Characters/"+actor+".png")
        add_image("Graphics/Trainers/PALDEA_QA_CARMINE.png")
        script = read("paldea-opening-starter.rb").decode("utf8")
        trip = script[script.index("module PaldeaExpansionGate"):script.index("module PaldeaProvincialTravel")]
        files["Data/MapIDSchoolTrip.rb"] = trip.encode("utf8")

    files[index_path] = serialize(index)
    files[tiles_path] = serialize(tiles)
    check(loads(files[index_path])==index and loads(files[tiles_path])==tiles, "Kitakami tables")

    def extend(source):
        marker = "BLUE_PALDEA_RASTER_PLAN={"
        ids = "IDS = [8000,8001,8002,8003,8012,8013,8014,8027,8028,8029,8031].freeze"
        check(source.count(marker)==1 and source.count(ids)==1, "Unexpected Paldea version")
        return source.replace(marker,marker+"\n"+"\n".join(lines)+"\n").replace(
            ids,ids.replace("8031]","8031,8063,8064]"))

    compiled = "Data/PluginScripts.rxdata"
    files[compiled] = replace_comp((base/compiled).read_bytes(),b"RegionStart.rb",extend)
    plugin = "Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb"
    files[plugin] = extend((base/plugin).read_text(encoding="utf-8-sig")).encode("utf8")
    files["Data/MapIDRegional.rb"] += b'\nload "Data/MapIDSchoolTrip.rb"\n'
