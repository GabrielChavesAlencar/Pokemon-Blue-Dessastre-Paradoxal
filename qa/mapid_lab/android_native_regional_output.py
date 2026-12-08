"""Validate compiled regional identities against the authenticated PBS files."""
import csv
import re

from qa.mapid_lab.android_compiler_output_types import compiled_load, verify_output_family
from qa.mapid_lab.android_integrated_compile_receipt import require

NEW_METADATA = {1074,2000,2002,2003,2004,4002}
TABLES = frozenset("Data/"+n for n in (
    "map_metadata.dat","map_connections.dat","metadata.dat","encounters.dat",
    "trainer_types.dat","trainers.dat","town_map.dat",
))
PBS = frozenset("PBS/"+n for n in (
    "map_metadata.txt","map_metadata_kanto.txt","encounters.txt","encounters_kanto.txt",
    "trainers_kanto.txt","trainer_types_kanto.txt",
))
HEADER = re.compile(r"^\[([^\]\r\n]+)\](?:\s*#.*)?$")


def sections(raw):
    for line in raw.decode("utf-8-sig").splitlines():
        match = HEADER.fullmatch(line.strip())
        if match:
            yield tuple(s.strip() for s in next(csv.reader([match[1]],strict=True)))


def scalar(s):
    return s.decode("utf-8") if type(s) is bytes else s


def numeric_keys(raw, *, versioned=False):
    out = set()
    for row in sections(raw):
        require(len(row)==1 or versioned and len(row)==2,"invalid numeric regional PBS section")
        require(all(v.isascii() and v.isdecimal() for v in row),"invalid numeric regional PBS identity")
        item = (int(row[0]), int(row[1]) if len(row)==2 else 0) if versioned else int(row[0])
        require(item not in out, "duplicate regional PBS identity")
        out.add(item)
    return out


def trainer_keys(raw, *, types=False):
    out = set()
    for row in sections(raw):
        if types:
            require(len(row)==1 and bool(row[0]),"invalid Kanto trainer type")
            key = row[0]
        else:
            require(len(row) in (2,3) and bool(row[0]) and bool(row[1]) and
                    (len(row)==2 or row[2].isascii() and row[2].isdecimal()),"invalid Kanto trainer identity")
            key = (row[0],row[1],int(row[2]) if len(row)==3 else 0)
        require(key not in out,"duplicate Kanto trainer identity")
        out.add(key)
    require(bool(out),"Kanto trainer source empty")
    return out


def prove(pbs, native, world):
    """Use bytes already bound to the owned source and native output receipt."""
    require(pbs.keys()==PBS and native.keys()==TABLES and len(world)==991,
            "wrong regional verification scope")
    for path,blob in native.items():
        verify_output_family(path,blob)
    loaded = {k:compiled_load(v) for k,v in native.items()}
    def attrs(table):
        return [row.attrs for row in loaded["Data/"+table+".dat"].values()]

    decades = numeric_keys(pbs["PBS/map_metadata.txt"])
    kanto = numeric_keys(pbs["PBS/map_metadata_kanto.txt"])
    total = decades | kanto | NEW_METADATA
    require(len(decades)==184 and all(9000<=mid<10000 for mid in decades) and
            len(kanto)==182 and all(0<mid<1000 for mid in kanto) and
            len(total)==372 and total<=world and
            {r["@id"] for r in attrs("map_metadata")}==total and len(attrs("map_metadata"))==372,
            "compiled metadata identities do not match Decades, Kanto and prologues")
    connections = loaded["Data/map_connections.dat"]
    require(len(connections)==110 and all(row[0] in world and row[3] in world for row in connections),
            "compiled connection ownership or count changed")
    home = [r.get("@home") for r in attrs("metadata") if r["@id"]==0]
    require(home==[[9032,12,16,2]],"compiled Decades Home is not projected")
    fast = [p[4] for row in attrs("town_map") for p in row["@point"] if len(p)>4 and p[4]]
    require(len(fast)==101 and all(9000<=mid<10000 and mid in world for mid in fast),
            "compiled Decades fast travel is not projected")

    es = numeric_keys(pbs["PBS/encounters.txt"],versioned=True)
    ks = numeric_keys(pbs["PBS/encounters_kanto.txt"],versioned=True)
    enc = attrs("encounters")
    compiled_base = {(r["@map"],r["@version"]) for r in enc if r["@pbs_file_suffix"] in ("",b"")}
    compiled_kanto = {(r["@map"],r["@version"]) for r in enc if r["@pbs_file_suffix"] in ("kanto",b"kanto")}
    require(len(es)==749 and all(9000<=m<10000 and m in world for m,v in es) and es==compiled_base and
            bool(ks) and all(0<m<1000 and m in world for m,v in ks) and ks==compiled_kanto and len(enc)==789,
            "compiled Decades and Kanto encounters do not match their projected sources")

    def trainer_id(row):
        key = row.get("@id")
        require(type(key) is list and len(key)==3,"compiled trainer lacks explicitly scoped identity")
        return scalar(key[0]),scalar(key[1]),key[2]
    typ = {scalar(row["@id"]) for row in attrs("trainer_types") if row["@pbs_file_suffix"] in ("kanto",b"kanto")}
    trainers = {trainer_id(row) for row in attrs("trainers") if row["@pbs_file_suffix"] in ("kanto",b"kanto")}
    require(typ==trainer_keys(pbs["PBS/trainer_types_kanto.txt"],types=True) and
            trainers==trainer_keys(pbs["PBS/trainers_kanto.txt"]),
            "compiled Kanto trainer or trainer-type identities do not match PBS")
    return {"metadata":len(total),"connections":len(connections),"decades_encounters":len(es),
            "kanto_encounters":len(ks),"kanto_trainers":len(trainers),"kanto_trainer_types":len(typ)}


def verify_owned(workshop, source, owner, transport, observed):
    """Read precisely the named PBS and attested native tables before export."""
    from qa.mapid_lab.android_compiler_output_receipt import validate_contract
    from qa.mapid_lab.android_integrated_compile_handoff import absolute_dir, verify_inventory
    from qa.mapid_lab.android_integrated_compile_receipt import observe, validate_source

    world = validate_source(source)
    verify_inventory(source,owner,transport)
    validate_contract(owner,observed)
    require(PBS <= transport.keys() and TABLES <= observed["files"].keys(),
            "regional receipt or source inventory is incomplete")
    with absolute_dir(workshop) as fd:
        pbs = {p:observe(fd,p,transport[p],keep=True) for p in sorted(PBS)}
        data = {p:observe(fd,p,observed["files"][p],keep=True) for p in sorted(TABLES)}
    return prove(pbs,data,world)
