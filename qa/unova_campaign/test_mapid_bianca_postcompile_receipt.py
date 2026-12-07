"""Synthetic postcompile receipts over the genuine mapped ledger; never runs the engine."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import sys
import struct
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import mapid_bianca_postcompile_receipt as r
from mapid_bianca_source_join import manifest_for
from scripts.mapid_windows.physical_prologue_package import PHYSICAL_SEAMS
from scripts.regions.stage import serialize
from server.ruby_marshal import RubyObject, RubyData, integer, loads

AUTH=Path.cwd()
ROOT_SHA="f3478411d201845aef046e8bb6458221bd2cb8c8b1833587f3b0929713b5427e"


def ledger():
    k=json.loads((AUTH/"qa/mapid_lab/kanto_remap_candidate.json").read_bytes())
    d=json.loads((AUTH/"qa/mapid_lab/decades_9000_source.json").read_bytes())
    kanto={x["candidate_id"] for x in [*k["maps"].values(),*k["supplements"]["k06_celadon_services"]["maps"].values()]}
    decades={int(x)+9000 for x in d["maps"]}
    base=kanto|decades|set(range(1000,1074))|set(range(2000,2211))|set(range(3000,3144))|set(range(4000,4007))|set(range(5000,5165))
    r.need(manifest_for(base)["keys_sha256"]==ROOT_SHA,"authentic pinned baseline fingerprint differs")
    return base,sorted(decades)


def obj(klass,**fields):
    return RubyObject(klass,{"@"+key:val for key,val in fields.items()})


def pack(data,*classes):
    return serialize(data,classes)


def encounter_fixture(decades):
    # Native encounter tables key rows by Ruby Symbol; don't mock parser results.
    def sym(s):
        raw=s.encode("ascii")
        return b":"+integer(len(raw))+raw
    pairs=[]
    for i in range(789):
        mid=decades[i%207]
        version=i//207
        k=f"{mid}_{version}"
        row=pack(obj("GameData::Encounter",map=mid,version=version,
                     pbs_file_suffix=b"" if i<749 else b"fixture_extra"),"GameData::Encounter")[2:]
        old_length=integer(3)
        prefix=b"o"+sym("GameData::Encounter")
        # Inject a canonical symbol-valued ID in the synthetic row body.
        if not row.startswith(prefix+old_length):
            raise ValueError("fixture encounter shape")
        row=prefix+integer(4)+row[len(prefix+old_length):]+sym("@id")+sym(k)
        pairs.extend([sym(k),row])
    raw=b"\x04\x08{"+integer(789)+b"".join(pairs)
    if len(loads(raw))!=789:
        raise ValueError("fixture encounter keys")
    return raw


def hoenn_fixture(path, compiled=False, wrong_tone=False):
    def cmd(code,params):
        return obj("RPG::EventCommand",code=code,indent=0,parameters=params)
    def shade(value):
        return cmd(223,[RubyData("Tone",struct.pack("<4d",value,value,value,0)),6])
    entries={}
    for eid,(name,dest,x,y) in r.HOENN_SIMPLE_DOORS[path].items():
        final=cmd(0,[])
        if compiled:
            audio=obj("RPG::AudioFile",name=b"Exit Door",volume=80,pitch=100)
            ops=[cmd(250,[audio]),shade(-254 if wrong_tone else -255),cmd(106,[8]),
                 cmd(201,[0,dest,x,y,2,1]),shade(0),final]
        else:
            ops=[cmd(201,[0,dest,x,y,2,0]),final]
        entries[eid]=obj("RPG::Event",name=name,id=eid,pages=[obj("RPG::Event::Page",list=ops)])
    return pack(obj("RPG::Map",width=20,events=entries),"RPG::Event","RPG::Event::Page","RPG::EventCommand","RPG::AudioFile")


def fixture():
    base,decades=ledger()
    ids=base|{1074,4078}
    index={i:obj("RPG::MapInfo",name=b"fixture",parent_id=0) for i in sorted(ids)}
    index[1074]=obj("RPG::MapInfo",name=b"BlueLab_johto_Elm Laboratory",parent_id=1002)
    index[4078]=obj("RPG::MapInfo",name=b"Casa da Bianca",parent_id=4002)
    raw_index=pack(index)
    tags={
        1074:obj("GameData::MapMetadata",id=1074,real_name=b"Elm Laboratory",outdoor_map=False),
        4002:obj("GameData::MapMetadata",id=4002,real_name=b"Nuvema Town",outdoor_map=True),
        2000:obj("GameData::MapMetadata",id=2000,real_name=b"Vila Littleroot",outdoor_map=True,snap_edges=True),
        2002:obj("GameData::MapMetadata",id=2002,dive_map_id=2003),
        2003:obj("GameData::MapMetadata",id=2003,dive_map_id=None),
        2004:obj("GameData::MapMetadata",id=2004,real_name=b"Casa do jogador",outdoor_map=False,snap_edges=False),
    }
    inherited=sorted(base-set(tags)-set(decades))[:182]
    for mid in decades[:184]+inherited:
        tags[mid]=obj("GameData::MapMetadata",id=mid)
    graph=[[a,b.encode(),c,d,e.encode(),f] for a,b,c,d,e,f in PHYSICAL_SEAMS]
    graph.extend([[decades[i],b"N",0,decades[i+1],b"S",0] for i in range(107)])
    controls={
        r.METADATA:pack(tags,"GameData::MapMetadata"),r.CONNECTIONS:pack(graph),
        r.ENCOUNTERS:encounter_fixture(decades),
        r.HOME:pack({0:obj("GameData::Metadata",home=[9032,12,16,2])},"GameData::Metadata"),
        r.TOWN:pack({0:obj("GameData::TownMap",point=[[None,None,None,None,n] for n in decades[:101]])},"GameData::TownMap"),
    }
    files={r.map_name(i):pack(obj("RPG::Map",width=i%255+1,events={})) for i in ids}
    files.update({p:hoenn_fixture(p) for p in r.HOENN_SIMPLE_DOORS})
    kalos={r.map_name(i):pack(obj("RPG::Map",width=i%255+1,events={},fixture_overlay=True)) for i in r.KALOS}
    plugins={r.START:b"synthetic start",r.TRAVEL:b"synthetic travel",r.TITLE:b"synthetic title"}
    sha=r.dg(b"synthetic compiled archive")
    nonce="a"*48
    lease=r._seal(baseline=base,source_index=raw_index,source_files=files,kalos_targets=kalos,
                  reviewed_controls=controls,retained_plugins=plugins,compiler_archive_sha256=sha,
                  nonce=nonce,source_kind="synthetic-receipt-exact-mapped-ledger")
    observed={**files,**kalos,**controls,**plugins,r.INDEX:raw_index,r.ARCHIVE:b"synthetic compiled archive",
              r.PHASE:b"geography",r.RECEIPT:(nonce+",42,2,2,1,20").encode("ascii")}
    return lease,observed,tuple(files)


class OptInPostcompileTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lease,cls.output,cls.names=fixture()

    def check(self,changes=None,names=None,markers=(),lease=None):
        raw=self.output if changes is None else self.output|changes
        return r._verify(lease or self.lease,raw,physical_names=self.names if names is None else names,present_markers=markers)

    def test_valid_synthetic_receipt_and_public_rejects_fixture(self):
        proof=self.check()
        self.assertEqual((proof["map_count"],proof["connections"],proof["legacy_metadata_count"]),(992,110,372))
        self.assertFalse(proof["native_gameplay_verified"])
        for option in (None,r.OPT_IN):
            with self.assertRaises(ValueError):
                r.verify_opt_in(self.lease,self.output,physical_names=self.names,present_markers=(),option=option)
        with self.assertRaises(ValueError):
            r.verify_opt_in(replace(self.lease,source_kind="authenticated-992"),self.output,
                            physical_names=self.names,present_markers=(),option=r.OPT_IN)
        with self.assertRaises(ValueError):
            r.seal_authenticated_source(baseline=self.lease.baseline,source_index=self.lease.index,source_files={},
               kalos_targets={},reviewed_controls={},retained_plugins={},compiler_archive_sha256="0"*64,
               nonce=self.lease.nonce,source_facts={},preflight_facts={},option=r.OPT_IN)

    def test_noncanonical_missing_swapped_and_extra_physical_paths(self):
        current=set(self.names)
        for names in (current-{r.map_name(4078)},current|{"Data/Map4079.rxdata"},
                      current-{r.map_name(9077)}|{"Data/Map8999.rxdata"},[*current,"Data/Map04078.rxdata"],
                      [*current,"data/map4078.rxdata"]):
            with self.subTest(size=len(names)),self.assertRaises(ValueError):
                self.check(names=names)

    def test_markers_archive_nonce_extra_and_index(self):
        for blocked in r.BLOCKED:
            with self.assertRaises(ValueError):
                self.check(markers={blocked})
        for mutations in ({r.PHASE:b"compiler"},{r.RECEIPT:b"stale,42,2,2,1,20"},
                          {r.ARCHIVE:b"other compiled archive"},{r.TRAVEL:b"altered travel"},
                          {r.INDEX:b"new map index"},{"Data/UnexplainedReceipt.bin":b"extra"}):
            with self.subTest(mutations=mutations),self.assertRaises(ValueError):
                self.check(mutations)

    def test_unexplained_engine_mutations(self):
        for name in (r.map_name(1074),r.map_name(9077),r.map_name(3005),r.map_name(4078),
                     r.map_name(4002),r.map_name(5002),r.map_name(2000),r.METADATA,r.CONNECTIONS,r.ENCOUNTERS):
            with self.subTest(name=name),self.assertRaises(ValueError):
                self.check({name:b"unexpected compiled bytes"})

    def test_only_reviewed_hoenn_door_normalization(self):
        p=r.map_name(2004)
        self.assertEqual(self.check({p:hoenn_fixture(p,compiled=True)})["normalized_hoenn"],[p])
        with self.assertRaises(ValueError):
            self.check({p:hoenn_fixture(p,compiled=True,wrong_tone=True)})

    def test_known_fields_still_rechecked_if_review_has_wrong_shape(self):
        def reseal(path,raw):
            return replace(self.lease,controls=tuple((p,r.dg(raw) if p==path else dg) for p,dg in self.lease.controls))
        mt=loads(self.output[r.METADATA])
        for mid,key,bad in ((4002,"@outdoor_map",False),(1074,"@real_name",b"Fake Elm"),
                            (2002,"@dive_map_id",4078),(2004,"@snap_edges",True)):
            fixture=deepcopy(mt)
            fixture[mid].attrs[key]=bad
            raw=pack(fixture,"GameData::MapMetadata")
            with self.subTest(mid=mid),self.assertRaises(ValueError):
                self.check({r.METADATA:raw},lease=reseal(r.METADATA,raw))
        graph=loads(self.output[r.CONNECTIONS])
        edits=[graph[:-1], [*graph[:3],*graph[3:-1],[4078,b"N",0,4002,b"S",0]]]
        for typed in edits:
            raw=pack(typed)
            with self.assertRaises(ValueError):
                self.check({r.CONNECTIONS:raw},lease=reseal(r.CONNECTIONS,raw))


if __name__=="__main__":
    unittest.main(verbosity=2)
