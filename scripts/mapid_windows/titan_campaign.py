"""Mount the two owned Klawf encounters on the approved west half of Area Three."""
from io import BytesIO
from pathlib import Path
import struct
from zipfile import ZipFile

from PIL import Image, ImageDraw
from scripts.mapid_windows.celadon_windows import check, verified, sha, loads, serialize
from scripts.mapid_windows.paldea_windows_habitat import THREE_ZIP
from scripts.mapid_windows.poco_kanto_west_stage import EVENT_CLASSES

MAP = "Data/Map8014.rxdata"
HABITAT = "Data/MapIDHabitat.rb"
BEFORE = "1fc2cf60889373712d44d10acded8a56404d59a45034d408bf304e0f03ab8139"
ACTOR = "4ad6ee1e3549c15afd9122fe1258049bd25dd03892e3d7167012e7ae5d650a48"
SCRIPTS = {
    "trial":"5a2c03b3ebfc15047c23d28963adb8f52c0084e711c9db0ade2ce2b9325c77b9",
    "native":"ce252f78f423716bd2530cbac8c52f0cac50b1c96e6357ee5373c6e8d7a2910b",
    "outdoors":"e4b4fc09607c97f783f20576fa82e2ba3aa7ed1b4b6d206118b3d0f7be748b3a",
}


def route(model, artazon):
    width,height = model["@width"],model["@height"]
    check((width,height)==(68,48), "Area Three needs its western raster")
    floor = set()
    for i,(n,) in enumerate(struct.iter_unpack("<H",model["@data"].data[20:20+2*width*height])):
        if n in (385,386):
            floor.add((i%width,i//width))
    for event in model["@events"].values():
        xy = (event.attrs["@x"],event.attrs["@y"])
        check(xy not in floor, "Actor obstructs a walkable tile")
    start = (3,25)
    goals = {(33,15),(41,17)}
    if artazon:
        goals.add((60,18))
    check(start in floor, "Missing Mesagoza landing")
    reached = {start}
    frontier = [start]
    while frontier:
        x,y = frontier.pop()
        for step in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if step in floor and step not in reached:
                reached.add(step)
                frontier.append(step)
    check(goals <= reached, "Unreachable Titan or Artazon approach")


# Existing project QA partner animation from stage_approved_klawf_outdoors.py.
def partner():
    sheet=Image.new("RGBA",(480,96))
    for frame in range(5):
        cell=Image.new("RGBA",(96,96))
        d=ImageDraw.Draw(cell)
        d.rounded_rectangle((23,37,66,88),8,fill="#627e45",outline="#3a4937",width=3)
        d.rectangle((28,70,39,93),fill="#494453")
        d.rectangle((48,70,59,93),fill="#494453")
        d.ellipse((30,12,61,47),fill="#c1a47d",outline="#494157",width=2)
        d.polygon([(30,21),(33,13),(49,8),(62,17),(58,34),(39,37),(33,31)],
                  fill="#ad9a86",outline="#4f4a54",width=2)
        d.rounded_rectangle((24,43,55,68),4,fill="#776750",outline="#494353",width=2)
        ax,ay=[(68,56),(67,44),(65,36),(77,40),(75,49)][frame]
        d.line(((61,48),(ax,ay)),fill="#738b53",width=8)
        d.ellipse((ax-3,ay-3,ax+3,ay+3),fill="#c8997a")
        sheet.paste(cell,(frame*96,0))
    out = BytesIO()
    sheet.save(out,format="PNG")
    return out.getvalue()


def attach(base, files, canyon, campaign, artazon=False):
    """Run after south_three. Install the Artazon gate only with its live return."""
    verified(canyon, THREE_ZIP)
    check(sha(files[MAP])==BEFORE, "Unexpected Area Three terrain or events")
    with ZipFile(canyon) as archive:
        incoming = loads(archive.read(MAP)).attrs["@events"]
    model = loads(files[MAP])
    events = model.attrs["@events"]
    check(events=={1:incoming[1]}, "Changed provincial return")
    for event_id in ([2,3,7] if artazon else [2,3]):
        events[event_id] = incoming[event_id]
    route(model.attrs, artazon)
    new_map = serialize(model,EVENT_CLASSES)
    check(loads(new_map)==model, "Invalid Area Three serialization")
    check(files[HABITAT].count(BEFORE.encode())==1, "Unbound Area Three habitat")
    assets = verified(base/"Graphics/Characters/object_KLAWF.png",ACTOR)
    with Image.open(BytesIO(assets)) as source:
        check(source.size==(256,256), "Klawf sheet changed")
        large = source.convert("RGBA").resize((512,512),Image.Resampling.NEAREST)
        buf = BytesIO()
        large.save(buf,format="PNG")
    raw = b"\n".join(verified(Path(campaign)/f"paldea_klawf_{name}.rb",pin)
                      for name,pin in SCRIPTS.items()).replace(b"\r\n",b"\n")
    # On a resumed save the trainer type may not yet be registered by the lighthouse.
    raw = raw.replace(b"ARVEN=PaldeaOpeningArven::TYPE",b"ARVEN=:PALDEA_QA_ARVEN")
    raw = raw.replace(b"  def self.partner_data\n", b"""  def self.partner_data
    return nil unless PaldeaOpeningLighthouse.register_arven(GameData::TrainerType,->(id) {
      pbResolveBitmap("Graphics/Trainers/#{id}") && pbResolveBitmap("Graphics/Characters/trainer_#{id}")
    })
""")
    raw = raw.replace(b"unless Spriteset_Map.ancestors.include?", b"if defined?(Spriteset_Map) && !Spriteset_Map.ancestors.include?")
    raw = raw.replace(b"    case result\n",b"""    case result
    when :unfinished
      pbMessage("Arven: Confira se sua equipe pode lutar e tente novamente.")
""")
    check(b"PaldeaOpeningLighthouse.register_arven" in raw and b"when :unfinished" in raw,
          "Windows battle bindings")
    added = {"Graphics/Characters/PaldeaQAKlawfTitan.png":buf.getvalue(),
             "Graphics/Trainers/PALDEA_QA_ARVEN_back.png":partner(),
             "Data/MapIDKlawf.rb":raw}
    for key,value in added.items():
        check(key not in files and (not (base/key).exists() or (base/key).read_bytes()==value),
              "Titan resource collision "+key)
    files.update(added)
    files[MAP] = new_map
    files[HABITAT] = files[HABITAT].replace(BEFORE.encode(),sha(new_map).encode())
    files["Data/MapIDRegional.rb"] += b'\nload "Data/MapIDKlawf.rb"\n'
