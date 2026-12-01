"""One additive, deterministic Map1000 profile; never writes a donor/user checkout."""
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import struct

from crash_recovery import file_bytes,is_dir
from windows_boot import need
from server.ruby_marshal import Reader,RubyObject,integer,loads
from windows_continue_state import MAP,MAP_SHA


MAP_ID=1000
HIGH_MAP="Data/Map1000.rxdata"
INDEX="Data/MapInfos.rxdata"
INDEX_SHA="cfc4878d93b9ad81d3c4ba574de51d433a09757e36685e1c26cf125439380343"
NAME=b"Blue MapID Lab 1000"
# Original black cells intentionally far outside the player/checkpoint at
# (12,16). The serialized and disk-only patterns differ in both regions.
CELLS={
    "left_disk_only":{(6,13):(904,1524),(7,13):(915,1532),(6,14):(472,929),(7,14):(472,920)},
    "right_disk_only":{(19,14):(904,1532),(20,14):(915,1524),(19,15):(472,920),(20,15):(472,929)},
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def symbol(value):
    return b":"+integer(len(value))+value


def build_index(original):
    need(sha(original)==INDEX_SHA and original[:3]==b"\x04\x08{","unknown original index")
    old=loads(original)
    need(MAP_ID not in old and 999 not in old and 0 not in old and 32 in old,"high map or alias occupied")
    reader=Reader(original)
    need(reader.take(1)==b"{" and reader.count()==len(old),"unexpected native map index")
    values={b"@scroll_x":384,b"@scroll_y":416,b"@name":NAME,b"@expanded":False,
            b"@parent_id":0,b"@order":len(old)+1}
    native=b"o"+symbol(b"RPG::MapInfo")+integer(len(values))
    for key,value in values.items():
        encoded = (b'"'+integer(len(value))+value if isinstance(value,bytes) else
                   b"F" if value is False else b"i"+integer(value))
        native+=symbol(key)+encoded
    new=original[:3]+integer(len(old)+1)+original[reader.i:]+b"i"+integer(MAP_ID)+native
    merged=loads(new)
    need({k:v for k,v in merged.items() if k!=MAP_ID}==old and
         merged[MAP_ID]==RubyObject("RPG::MapInfo",{k.decode():v for k,v in values.items()}),
         "additive index changed legacy entries")
    return new


def paint(original, disk):
    need(sha(original)==MAP_SHA,"wrong low-map control")
    before=loads(original).attrs
    table=before["@data"].data
    need(struct.unpack_from("<5I",table)==(3,24,26,3,1872) and original.count(table)==1,
         "unrecognized pinned map payload")
    after=bytearray(table)
    for group in CELLS.values():
        for (x,y), variants in group.items():
            i=y*24+x
            need(tuple(struct.unpack_from("<H",table,20+2*(i+624*z))[0] for z in range(3))==(472,0,0),
                 "cannot overwrite an existing map tile witness")
            struct.pack_into("<H",after,20+2*i,variants[int(disk)])
    new=original.replace(table,bytes(after),1)
    changed=loads(new).attrs
    need({k:v for k,v in changed.items() if k!="@data"}=={k:v for k,v in before.items() if k!="@data"},
         "non-tile native data changed")
    return new


@dataclass(frozen=True)
class Overlay:
    index:bytes
    serialized:bytes
    disk:bytes

    @classmethod
    def from_runtime(cls,runtime):
        not_occupied(runtime)
        source=file_bytes(runtime/MAP)
        return cls(build_index(file_bytes(runtime/INDEX)),paint(source,False),paint(source,True))

    def facts(self):
        return {"map":MAP_ID,"profile":"disposable additive Blue-MapID-Lab",
                "new_index_entry":NAME.decode(),"original_index_sha256":INDEX_SHA,
                "augmented_index_sha256":sha(self.index),"serialized_map_sha256":sha(self.serialized),
                "disk_only_map_sha256":sha(self.disk),"legacy_control_unchanged_sha256":MAP_SHA}

    def verify(self,runtime,*,disk):
        need(file_bytes(runtime/INDEX)==self.index and
             file_bytes(runtime/HIGH_MAP)==(self.disk if disk else self.serialized) and
             sha(file_bytes(runtime/MAP))==MAP_SHA and
             not any(os.path.lexists(runtime/"Data"/n) for n in ("Map000.rxdata","Map999.rxdata")),
             "wrong exact high checkpoint profile")

    def mount(self,runtime,*,disk):
        need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true","hosted Windows only")
        runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
        staged=(runtime==runner/"w07b2a-install"/"Blue-MapID-Lab"/"runtime" if disk else
                runtime.name=="fixture-runtime" and runtime.parent.parent==runner and
                runtime.parent.name.startswith("w07b2a-title-"))
        need(staged and is_dir(runtime) and is_dir(runtime/"Data") and runtime==runtime.resolve(strict=True),
             "outside the exact disposable Lab runtime paths")
        not_occupied(runtime)
        need(Overlay.from_runtime(runtime)==self,"variant source changed")
        # The only modified donor-derived file is this isolated index;
        # the original profile and each indexed donor map remain unmodified.
        with (runtime/HIGH_MAP).open("xb") as out:
            out.write(self.disk if disk else self.serialized)
        (runtime/INDEX).write_bytes(self.index)
        self.verify(runtime,disk=disk)


def not_occupied(runtime):
    need(not any(os.path.lexists(runtime/"Data"/n) for n in ("Map000.rxdata","Map999.rxdata","Map1000.rxdata")),
         "existing high map or alias file is occupied; refusing to write")
