"""Build the primary Mahalo Lillie entry for a disposable native proof."""
from alola_route01_primary import require
from alola_route01_primary_home import CLASSES
from alola_route01_primary_mahalo import IKI, IKI_PAD, MAHALO, TRAIL_PAD, TRAIL_PORT, trail_event
from alola_route01_primary_starter import path, starter_event
from server.ruby_marshal import loads
from stage import serialize

SITE, CAST, ID = (11,14), (11,13), 2
NAME = b"Alola: Lillie em Mahalo"
CHARACTER = b"AlolaNeutralQASprite"
CALL = b"BlueAlolaPrimaryNebbyEntry.interact"


def lillie_event():
    e = starter_event()
    e.attrs.update({"@id":ID, "@name":NAME, "@x":CAST[0], "@y":CAST[1]})
    pg = e.attrs["@pages"][0].attrs
    pg["@graphic"].attrs.update({"@character_name":CHARACTER, "@direction":2})
    pg["@list"][0].attrs["@parameters"] = [CALL]
    return e


def entry_path(floor):
    require(CAST in floor, "Lillie would stand off the existing Kanto tread")
    return path(TRAIL_PAD,SITE,floor-{CAST,TRAIL_PORT})


def wire_lillie(blob,floor,registry):
    records=registry["maps"]
    key="alola:usum:mahalo_trail"
    require([k for k,r in records.items() if r.get("id")==MAHALO]==[key] and
            records[key].get("owner")=="alola","Mahalo owner changed")
    m=loads(blob)
    a=m.attrs
    expected={1:trail_event(1,TRAIL_PORT,(IKI,*IKI_PAD),2)}
    require((a["@width"],a["@height"])==(26,31) and a["@events"]==expected,
            "Mahalo actor or port already owned")
    entry_path(floor)
    a["@events"][ID]=lillie_event()
    raw=serialize(m,extra_classes=CLASSES)
    require(loads(raw)==m,"Lillie action serialization changed")
    return raw
