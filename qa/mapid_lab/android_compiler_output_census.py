"""Read-only source census of the pinned upstream Decades compile archive.

No engine, assets beyond these input blobs, saves, workshop or installation.
Network reads are exact official source commit plus verified Git object IDs.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1
import re
import urllib.request
import urllib.error
import zlib

from server.ruby_marshal import RubyObject, loads
from qa.mapid_lab.android_compiler_output_types import compiled_load, decode_animation, DECLARED_DATA, STATIC_AUDITED, verify_output_family

UPSTREAM = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
ORIGIN = "https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/"
PINNED = {
    "PkmnAnimations.rxdata": ("bfba2e4fec955f46ad263816e54bd5deec5f1c5c", 14757130),
    "PluginScripts.rxdata": ("b3d777e59e766b6008cc1944873b39ca82fc5c27", 1260866),
    "Scripts.rxdata": ("0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35", 1081746),
    "abilities.dat": ("9530a79f615f89518861135fe5abec4f4bf9b995", 30422),
    "berry_plants.dat": ("45531a82424e6978bdd3b58b163a1dea8059e35d", 2788),
    "dungeon_parameters.dat": ("a8cda0b1579a879d3327d40fa0f8efc3e9ed97a3", 706),
    "dungeon_tilesets.dat": ("623b35843c523d46ed059c147f87e974c4533909", 1202),
    "encounters.dat": ("6f6a4ec311a4ef416ea8b97ff6c9d36cb391b2f4", 156304),
    "items.dat": ("a95f40c9ae7e7b6616d2b2de181946a4f46fa42c", 284663),
    "map_connections.dat": ("0ba94359df472e358cfe3fa92192fc82832db5b6", 4),
    "map_metadata.dat": ("e3c86a7a94768495dfc84a6931b156a903abcc34", 26486),
    "messages_core.dat": ("9d73de5e89c59898cb961ae3747c01a797ca19c5", 963572),
    "messages_game.dat": ("f5a268da0123b604d4b05add235251162755ecb9", 1450255),
    "metadata.dat": ("349b6ae53cec19a7ce7826ccd9d026bb72795225", 453),
    "move2anim.dat": ("4fa5be194170c8046264784af8421766549d3052", 15965),
    "moves.dat": ("698261511dcc72b5403c39da2e9bea0d57d58ebc", 249702),
    "phone.dat": ("1de4ab7ffb992d43d7ae515eb21d2496573e090a", 3354),
    "player_metadata.dat": ("1ca45bc726e5ca9b0d481012cebd3197f1994d68", 3204),
    "regional_dexes.dat": ("0ae0c09ed12ffaacb6485e2d650036e9545d709c", 22059),
    "ribbons.dat": ("3b91dedc0fa7cfd2a283d1ae8b4ff70e896f6792", 27335),
    "species.dat": ("ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d", 1530344),
    "species_metrics.dat": ("08b6201d838e250fab048f64094bee4c6cd1fa35", 153286),
    "town_map.dat": ("2c31ad614f582ba2c6037bc3898870e84506f4a1", 15149),
    "trainer_lists.dat": ("152fda61e24f058fbecabb24a62f075afb21fa2c", 354109),
    "trainer_types.dat": ("f21d3c70fb87eb589048d04bb3acb0510166b28d", 71822),
    "trainers.dat": ("591a6285f842f627c43791a0cecede66d9f2b970", 1305787),
    "types.dat": ("257465d84b9aecb0302b1d03c47e2a71a3b9036f", 1611),
}
DATA_PATH = re.compile(r"\bData/([^'\"\s]+)")
TYPES = re.compile(r"\b(?:DATA_FILENAME|DATA_FILE_[A-Z]+|FILENAME)\s*=\s*['\"]([a-z0-9_]+\.dat)['\"]")
PRODUCER = re.compile(r"\bsave_data\s*\(|\b(?:File|FileTest)\.(?:binwrite|write|open|delete|unlink|rename)\s*\(|\b(?:compile|pbSave)[A-Za-z0-9_]*")
SAVE_AHEAD = re.compile(r"\bsave_data\b|\b(?:File|FileTest)\.(?:binwrite|write|open|delete|unlink|rename)\b|\b(?:DATA_FILENAME|DATA_FILE[A-Z_]+)\b")


def obtain(name, pinned):
    blob, count = pinned
    req = urllib.request.Request(ORIGIN + UPSTREAM + "/Data/" + name,
                                 headers={"User-Agent": "BlueMapID-source-census"})
    for tries in range(3):
        try:
            with urllib.request.urlopen(req, timeout=25) as response:
                if response.geturl() != req.full_url:
                    raise ValueError("unexpected redirect of pin")
                data = response.read(count+1)
            break
        except (urllib.error.URLError, TimeoutError) as exc:
            if tries == 2 or isinstance(exc, urllib.error.HTTPError) and exc.code not in (408,429,500,502,503,504):
                raise
    ident = sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()
    if len(data) != count or ident != blob:
        raise ValueError("wrong pinned upstream bytes: " + name)
    return name, data


def unpack(raw):
    d = zlib.decompressobj()
    b = d.decompress(raw, 8_000_001)
    if not d.eof or d.unconsumed_tail or d.unused_data or len(b) > 8_000_000:
        raise ValueError("unbounded source row")
    return b.decode("utf-8", errors="replace")


def zrows(blobs):
    core = loads(blobs["Scripts.rxdata"])
    assert all(type(r) is list and len(r) == 3 and type(r[1]) is bytes for r in core)
    for i, label, compressed in core:
        yield "core", str(i) + ":" + label.decode("utf8"), unpack(compressed)
    plugins = loads(blobs["PluginScripts.rxdata"])
    assert all(type(r) is list and len(r) == 3 and type(r[0]) is bytes for r in plugins)
    for group, _, sources in plugins:
        for filename, raw in sources:
            yield "plugin", group.decode("utf8") + "/" + filename.decode("utf8"), unpack(raw)


def ruby_shape(raw):
    o = compiled_load(raw)
    if type(o) is dict:
        return "hash values " + str(sorted({x.name if isinstance(x,RubyObject) else type(x).__name__ for x in o.values()})) + " count=" + str(len(o))
    if type(o) is list:
        return "array rows " + str(sorted({x.name if isinstance(x,RubyObject) else type(x).__name__ for x in o})) + " count=" + str(len(o))
    if isinstance(o,RubyObject):
        return "object " + o.name
    return type(o).__name__


def census(blobs):
    for name in sorted(blobs):
        if name.endswith(".dat") or name == "PkmnAnimations.rxdata":
            try:
                shape = ruby_shape(blobs[name])
            except ValueError as exc:
                shape = "UNKNOWN: " + str(exc)
            print("PIN_DATA", name, len(blobs[name]), shape)
    for rel in sorted(STATIC_AUDITED):
        verify_output_family(rel,blobs[rel.removeprefix("Data/")])
    print("PIN_OUTPUT_FAMILIES_VERIFIED", len(STATIC_AUDITED))
    try:
        anim = decode_animation(blobs["PkmnAnimations.rxdata"])
    except ValueError as exc:
        print("PIN_ANIMATION_PRODUCER_KNOWN_PAYLOAD_NOT_APPROVED", str(exc))
    else:
        print("PIN_ANIMATION_WRAPPERS_RESEARCH_ONLY", anim.name, len(anim.rows), sorted(anim.ivars),
              sorted({(type(x).__name__,x.name,tuple(sorted(x.attrs if isinstance(x,RubyObject) else x.ivars))) for x in anim.rows if x is not None}))
    rows = list(zrows(blobs))
    core_sources = {label:src for kind,label,src in rows if kind == "core"}
    assert "save_data(self::DATA, \"Data/#{self::DATA_FILENAME}\")" in core_sources["440523:GameData"]
    for rel, cls in DECLARED_DATA.items():
        section = next(text for tag,text in core_sources.items() if tag.split(":",1)[1] == cls)
        assert re.search(r"\bDATA_FILENAME\s*=\s*['\"]"+re.escape(rel[5:])+r"['\"]",section), rel
    for section, filenames in {
        "941446:PluginManager": ("PluginScripts.rxdata",),
        "743756:Intl_Messages": ("messages_core.dat", "messages_game.dat"),
        "404551:Compiler_CompilePBS": ("map_connections.dat", "move2anim.dat", "PkmnAnimations.rxdata",
                                      "regional_dexes.dat", "trainer_lists.dat"),
    }.items():
        for filename in filenames:
            assert any(('"Data/'+filename+'"') in l and ("save_data" in l or "File.open" in l)
                       for l in core_sources[section].splitlines() if not l.strip().startswith("#")), filename
    print("PIN_OUTPUT_PRODUCER_LINKS",len(STATIC_AUDITED), "PkmnAnimations.rxdata=producer-only")
    print("PINNED_SOURCE_ROWS", sum(k == "core" for k, _, _ in rows), sum(k == "plugin" for k, _, _ in rows))
    for kind, label, source in rows:
        targets = {
            "446875:Compiler": ((1009,1118),),
            "404551:Compiler_CompilePBS": ((574,598),(1290,1317)),
            "800216:Compiler_MapsAndEvents": ((422,442),(1700,1880)),
            "342135:Trainer": ((1,35),), "487544:PhoneMessage": ((1,35),),
        }
        if label in targets:
            selected = source.splitlines()
            for first,last in targets[label]:
                for n in range(first, min(last,len(selected))+1):
                    line = selected[n-1].strip()
                    if line and not line.startswith("#"):
                        print("PIN_CONTEXT", label, n, line[:250])
        method = ""
        cls = []
        for lineno, line in enumerate(source.splitlines(), 1):
            clean = line.strip()
            if clean.startswith("#"):
                continue
            m = re.match(r"def\s+([^(\s]+)", clean)
            if m:
                method = m[1]
            c = re.match(r"class\s+([A-Za-z_][\w:]*)\b", clean)
            if c:
                cls.append(c[1])
                if c[1] in ("PBAnimations","PBAnimation"):
                    print("PIN_ANIMATION_SOURCE",kind,label,lineno,clean[:150])
            m = TYPES.search(line)
            if m:
                print("PIN_CONST", kind, label, lineno, cls[-1] if cls else "-", m[1])
            if SAVE_AHEAD.search(clean):
                if ("save_data" in clean or "Data/" in clean or
                    "compile" in label.casefold() or "compiler" in label.casefold()):
                    print("PIN_IO", kind, label, lineno, method, clean[:350])
            if "Compiler" in label and (method.endswith("compile_pbs_files") or method.endswith("compile_all") or
                                        method.endswith("compile_maps")) and PRODUCER.search(clean):
                print("PIN_FLOW", kind, label, lineno, method, clean[:250])


def main():
    with ThreadPoolExecutor(max_workers=6) as pool:
        blobs = dict(pool.map(lambda args: obtain(*args), PINNED.items()))
    print("DECADES_SOURCE_PIN_OK", UPSTREAM, len(blobs), sum(map(len,blobs.values())))
    census(blobs)


if __name__ == "__main__":
    main()
