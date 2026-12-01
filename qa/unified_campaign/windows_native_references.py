"""Parse typed RMXP/PBS references without compiling, loading Ruby, or saves."""
from __future__ import annotations

import hashlib
import re

from qa.unified_campaign import preflight
from qa.unified_campaign.johto_mapping import attributes, map_id, RemapBlocked
from qa.unified_campaign.johto_pbs_mapping import MAP_METADATA_KEYS
from server.ruby_marshal import loads

OPPOSITE={"N":"S","S":"N","E":"W","W":"E"}

HEAD = re.compile(r"\[(\d{1,3})(?:,(\d{1,3}))?\]\Z")
EDGE = re.compile(r"(\d{1,3})\s*,\s*(North|South|East|West|N|S|E|W)\s*,\s*-?\d+\s*,\s*(\d{1,3})\s*,\s*(North|South|East|West|N|S|E|W)\s*,\s*-?\d+\Z",re.I)
XY = re.compile(r"\d{1,3}\s*,\s*\d+\s*,\s*\d+\Z")
NATIVE_COLUMNS = {
    "map_metadata.dat": ("GameData::MapMetadata","@id","compiled_metadata"),
    "encounters.dat": ("GameData::Encounter","@map","compiled_encounter"),
}


def target(kind,val,where,record,unresolved):
    if map_id(val):
        record(kind,val,where)
    else:
        unresolved("invalid_typed_target",where)


def read_pbs(raw,kind,record,unresolved):
    rows=0
    section=None
    for i,line in enumerate(raw.decode("utf-8-sig").splitlines(),1):
        line=line.split("#",1)[0].strip()
        if not line:
            continue
        where=f"PBS/{kind}/line{i}"
        if kind=="map_connections.txt":
            row=EDGE.fullmatch(line)
            if row:
                for pos in (1,3):
                    target("pbs_connection_endpoint",int(row[pos]),where,record,unresolved)
                rows+=1
            else:
                unresolved("unrecognized_pbs_connection",where)
            continue
        if line.startswith("["):
            section=HEAD.fullmatch(line)
            if not section or (kind=="map_metadata.txt" and section[2] is not None):
                section=None
                unresolved("unrecognized_pbs_section",where)
            else:
                target("pbs_metadata_section" if kind=="map_metadata.txt" else "pbs_encounter_section",
                       int(section[1]),where,record,unresolved)
                rows+=1
            continue
        if not section:
            unresolved("pbs_value_outside_section",where)
        elif kind=="map_metadata.txt":
            name,sep,value=(token.strip() for token in line.partition("="))
            if not sep or name.encode() not in MAP_METADATA_KEYS:
                unresolved("unreviewed_map_metadata_key",where)
            elif name=="HealingSpot" and XY.fullmatch(value):
                target("pbs_healing_map",int(value.split(",")[0]),where,record,unresolved)
            elif name=="DiveMap" and re.fullmatch(r"\d{1,3}",value):
                target("pbs_dive_map",int(value),where,record,unresolved)
            elif name in ("HealingSpot","DiveMap"):
                unresolved("malformed_map_metadata_reference",where)
    return rows


def compiled_edges(obj,key,record,unresolved):
    if not isinstance(obj,list):
        raise RemapBlocked("unexpected_compiled_connections",key)
    for i,row in enumerate(obj,1):
        where=f"{key}/row{i}"
        if (not isinstance(row,list) or len(row)!=6 or
                any(type(row[pos]) is not int for pos in (0,2,3,5))):
            unresolved("unrecognized_compiled_connection",where)
            continue
        a,b=(row[pos].decode("ascii",errors="replace") if isinstance(row[pos],bytes) else ""
             for pos in (1,4))
        if a not in OPPOSITE or b!=OPPOSITE[a]:
            unresolved("unrecognized_compiled_connection",where)
            continue
        for pos in (0,3):
            target("compiled_connection_endpoint",row[pos],where,record,unresolved)
    return len(obj)


def native_layers(game, part, record, unresolved):
    files={}
    def get(rel):
        w=game/rel
        try:
            blob=preflight.checked_path(w,kind="file",maximum=preflight.MAX_MAP).read_bytes()
        except FileNotFoundError:
            unresolved("required_reference_layer_absent",rel)
            return None
        files[rel]={"sha256":hashlib.sha256(blob).hexdigest(),"bytes":len(blob)}
        return blob

    for label in ("map_metadata.txt","map_connections.txt","encounters.txt"):
        key="PBS/"+label
        raw=get(key)
        if raw is not None:
            files[key]["rows"]=read_pbs(raw,label,record,unresolved)
    for label in ("System.rxdata","CommonEvents.rxdata","Scripts.rxdata","PluginScripts.rxdata",
                  "map_metadata.dat","map_connections.dat","encounters.dat"):
        key="Data/"+label
        raw=get(key)
        if raw is None:
            continue
        obj=loads(raw)
        if label=="System.rxdata":
            system=attributes(obj,"RPG::System",key)
            target("system_start",system.get("@start_map_id"),key+"/start",record,unresolved)
            if system.get("@edit_map_id"):
                target("system_editor_map",system["@edit_map_id"],key+"/editor",record,unresolved)
        elif label=="CommonEvents.rxdata":
            if not isinstance(obj,list):
                raise RemapBlocked("unexpected_common_event_table",key)
            ids=[(i,e) for i,e in enumerate(obj) if e is not None]
            for i,e in ids:
                where=f"{key}/common{i}"
                row=attributes(e,"RPG::CommonEvent",where)
                if i==0 or row.get("@id")!=i:
                    raise RemapBlocked("unexpected_common_event_id",where)
                part(row.get("@list"),where,record,unresolved)
            files[key]["rows"]=len(ids)
        elif label in ("Scripts.rxdata","PluginScripts.rxdata"):
            if not isinstance(obj,list):
                raise RemapBlocked("unexpected_opaque_scripts_table",key)
            files[key]["opaque_sections"]=len(obj)
            unresolved("script_archive_not_statically_resolved",key)
        elif label in NATIVE_COLUMNS:
            typ,field,family=NATIVE_COLUMNS[label]
            if not isinstance(obj,dict):
                raise RemapBlocked("unexpected_compiled_map_table",key)
            for index,row in enumerate(obj.values(),1):
                where=f"{key}/row{index}"
                attrs=attributes(row,typ,where)
                target(family,attrs.get(field),where,record,unresolved)
                if label=="map_metadata.dat":
                    if attrs.get("@dive_map_id"):
                        target("compiled_dive_map",attrs["@dive_map_id"],where,record,unresolved)
                    if attrs.get("@teleport_destination"):
                        loc=attrs["@teleport_destination"]
                        if isinstance(loc,list) and len(loc)==3 and all(type(v) is int for v in loc):
                            target("compiled_healing_map",loc[0],where,record,unresolved)
                        else:
                            unresolved("malformed_compiled_healing_reference",where)
            files[key]["rows"]=len(obj)
        else:  # Essentials 21.1 normalizes PBS sides to N/E/S/W strings.
            files[key]["rows"]=compiled_edges(obj,key,record,unresolved)
    return files
