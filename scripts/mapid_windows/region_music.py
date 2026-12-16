"""Bind existing Windows tracks only after checking their integral local digests."""
import json
from scripts.mapid_windows.celadon_windows import HERE, check, verified, loads

CATALOG = "309edfde83119810235f670a68a2879196ff53d7b764a11c137f3e0fe78c096e"

# Names are from the Windows map index. Never guess a song by ID proximity.
FIELD = {
    3014: ("Floaroma Town", "DPPT40"),
    3022: ("Route 203", "DPPT28"),
    3048: ("Route 225", "DPPT79"),
    3049: ("Route 225 more", "DPPT79"),
    3052: ("Route 228", "DPPT80"),
    3053: ("Route 228", "DPPT80"),
    3057: ("Oreburgh Gate", "DPPT30"),
    3060: ("Eterna Forest", "DPPT44"),
    3061: ("Eterna Forest", "DPPT44"),
    3066: ("Stark Mountian", "DPPT113"),
    3067: ("Stark Mountain", "DPPT113"),
    3069: ("Lake Acuity", "DPPT9"),
    3087: ("Lake Valor", "DPPT9"),
    3088: ("Lake Valor", "DPPT9"),
    3098: ("Floaroma Town", "DPPT40"),
    5006: ("FLORESTA", "XY14"),
    5035: ("CINTILANTE_ESCAVACAO", "XY54"),
    5036: ("CINTILANTE_GALERIA", "XY54"),
    5071: ("LAB_SYCAMORE", "XY38"),
    5097: ("LUMIOSE_NORTE", "XY37"),
    5098: ("LUMIOSE_ROUGE_ISOLADA", "XY37"),
    5099: ("LUMIOSE_SUL", "XY37"),
    5124: ("R15", "XY90"),
    5142: ("SNOWBELLE", "XY111"),
    5143: ("SNOWBELLE_ALA_LESTE", "XY111"),
    5144: ("SNOWBELLE_ALA_OESTE", "XY111"),
    5160: ("VILA_POKEMON", "XY114"),
}


def bind(base, files):
    catalog = json.loads(verified(HERE/"region_music_catalog.json", CATALOG))
    tracks = []
    for key, (name, digest) in catalog.items():
        rel = "Audio/BGM/" + name
        data = verified(base/rel, digest)
        check(data.startswith(b"OggS") and not (base/rel).is_symlink(), name)
        check(rel not in files or files[rel] == data, "Conflicting audio " + name)
        tracks.append(f'{key}: [{json.dumps(name,ensure_ascii=False)},{len(data)}]')
    index = loads(files["Data/MapInfos.rxdata"])
    fields = []
    for mid, (owner, key) in FIELD.items():
        check(key in catalog and index[mid].attrs["@name"] == owner.encode(), str(mid))
        fields.append(f"{mid}=>:{key}")
    script = (HERE/"region_music.rb").read_text(encoding="utf8")
    for marker, entries in [("__CUES__", tracks), ("__MAP_CUES__", fields)]:
        check(script.count(marker)==1, "Regional music template")
        script = script.replace(marker, "{"+",".join(entries)+"}")
    path = "Data/MapIDRegionMusic.rb"
    entry = "Data/MapIDRegional.rb"
    check(path not in files and not (base/path).exists() and path.encode() not in files[entry],
          "Duplicate regional music")
    files[path] = script.encode()
    files[entry] += f'\nload "{path}"\n'.encode()
