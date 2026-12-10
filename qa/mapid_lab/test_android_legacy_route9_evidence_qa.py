from copy import deepcopy
from hashlib import sha256
import json
import struct
import unittest
import zlib

from server.ruby_marshal import RubyObject, integer
from qa.mapid_lab.android_legacy_route9_evidence_qa import (
    CENTER, CORE, FIXTURE, INDEX, INSTALL, MOUNT_KIND, RECEIPT, ROUTE,
    TILESETS, bind_destination, record, verify_pair,
)

MARKER = "MAPID_ANDROID_ROUTE9_SYNTHETIC_CONTINUE_CONTRACT_OK"


def ruby(value):
    def sym(name):
        return b":" + integer(len(name)) + name.encode("ascii")
    if value is None:
        return b"0"
    if type(value) is int:
        return b"i" + integer(value)
    if isinstance(value, bytes):
        return b'"' + integer(len(value)) + value
    if isinstance(value, list):
        return b"[" + integer(len(value)) + b"".join(map(ruby, value))
    if isinstance(value, dict):
        return b"{" + integer(len(value)) + b"".join(ruby(k) + ruby(v) for k, v in value.items())
    if type(value) is RubyObject:
        return (b"o" + sym(value.name) + integer(len(value.attrs)) +
                b"".join(sym(k) + ruby(v) for k, v in value.attrs.items()))
    raise TypeError(type(value))


def wire(value):
    return b"\x04\x08" + ruby(value)


def png(pixel):
    def chunk(typ, data):
        return struct.pack(">I", len(data)) + typ + data + struct.pack(">I", zlib.crc32(typ+data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1,1,8,2,0,0,0)) +
            chunk(b"IDAT", zlib.compress(b"\x00"+pixel)) + chunk(b"IEND", b""))


def sample():
    target_ids = set(range(1,180)) | {309,347,349}
    ids = target_ids | set(range(1000,1808)) | {9001}
    index = {i: RubyObject("RPG::MapInfo", {"@name": b"QA area"}) for i in ids}
    index[347].attrs["@name"] = b"Route 9"
    index[349].attrs["@name"] = b"Rock Tunnel Pokemon Center"
    mapping = {str(i+1000): mid for i,mid in enumerate(sorted(target_ids-{309,347,349}))}
    mapping.update({"39":309, "86":347, "88":349})
    tileset_id = 1035
    tiles = RubyObject("RPG::Tileset", {"@id":tileset_id, "@tileset_name":b"QA route atlas",
                                      "@autotile_names":[b"QA water",b"",b"",b"",b"",b"",b""]})
    route = RubyObject("RPG::Map", {"@width":72, "@height":75, "@tileset_id":tileset_id,
                                  "@events":{2: RubyObject("RPG::Event", {"@id":2})}})
    center = RubyObject("RPG::Map", {"@width":18,"@height":16,"@tileset_id":tileset_id,"@events":{}})
    observed = {
        INDEX: wire(index), ROUTE: wire(route), CENTER: wire(center), TILESETS: wire({tileset_id:tiles}),
        INSTALL: json.dumps(dict(maps=mapping, source="Essentials FRLG 21.1", lab_only=True,
                                 mapid_runtime="BlueMapIDLabWindows-v1",content_stage="K06_CELADON_SERVICES_CI")).encode(),
        "Graphics/Tilesets/QA route atlas.png": png(b"\xff\x00\x00"),
        "Graphics/Autotiles/QA water.png": png(b"\x00\x00\xff"),
    }
    trusted = dict(kind=MOUNT_KIND,core=CORE,nonce="d"*32,scope_digest="c"*64,
                   files={k:record(v) for k,v in observed.items()})
    return trusted, observed, tiles, index, route


class Evidence(unittest.TestCase):
    def setUp(self):
        self.t,self.b,self.tiles,self.index,self.route=sample()
        self.dst=bind_destination(self.t,self.b)
        self.launch = dict(lab_scope="isolated-generated-slot",fixture=FIXTURE,profile="JoiPlay mkxp-z",
                           renderer="e"*64,fresh_id="1"*32,continue_id="2"*32,source_sha="3"*64,
                           payload_sha="4"*64,rollback_sha="5"*64)
        def phase(key, loader):
            return dict(launch_id=self.launch[key],loader=loader,renderer=self.launch["renderer"],scene="Scene_Map",
                        point=[347,12,20],home=[349,7,8],event=2,passable=True,active_factory_id=347,
                        cached_factory_ids=[347,349],scene_map_is_factory_map=True,
                        route_asset_identity=deepcopy(self.dst["route_asset_identity"]))
        self.e=dict(schema=RECEIPT,core=CORE,nonce=self.dst["nonce"],scope_digest=self.dst["scope_digest"],
                    fresh=phase("fresh_id","new_game"),continued=phase("continue_id","stock_continue"),
                    synthetic_slot={f"{k}_{period}":self.launch[f"{k}_sha"]
                                    for k in ("source","payload","rollback") for period in ("before","after")})

    def rewrite_private(self, key, data):
        self.b[key]=data
        self.t["files"][key]=record(data)

    def test_two_distinct_observations_cannot_claim_pixels_or_device(self):
        report=verify_pair(self.dst,self.launch,self.e)
        self.assertEqual(report["coherent_observations"],2)
        self.assertEqual([report[k] for k in ("origin","target","healing")],[604,347,349])
        self.assertFalse(any(report[k] for k in ("verifies_pixels","attests_device","migrates_user_save")))

    def test_wrong_projection_even_with_remade_file_record(self):
        marker=json.loads(self.b[INSTALL])
        marker["maps"]["86"],marker["maps"]["88"]=marker["maps"]["88"],marker["maps"]["86"]
        self.rewrite_private(INSTALL,json.dumps(marker).encode())
        with self.assertRaisesRegex(ValueError,"Kanto projection"):
            bind_destination(self.t,self.b)

    def test_relabelled_destination_rejected(self):
        self.index[347].attrs["@name"]=b"Not Route 9"
        self.rewrite_private(INDEX,wire(self.index))
        with self.assertRaisesRegex(ValueError,"owner changed"):
            bind_destination(self.t,self.b)

    def test_old_id_must_not_be_in_target_index(self):
        del self.index[180-1]
        self.index[604]=RubyObject("RPG::MapInfo",{"@name":b"Route 9 old"})
        self.rewrite_private(INDEX,wire(self.index))
        with self.assertRaisesRegex(ValueError,"legacy map 604"):
            bind_destination(self.t,self.b)

    def test_map_anchor_without_event_rejected(self):
        self.route.attrs["@events"]={}
        self.rewrite_private(ROUTE,wire(self.route))
        with self.assertRaisesRegex(ValueError,"event 2"):
            bind_destination(self.t,self.b)

    def test_atlas_swap_same_size_and_ihdr(self):
        path="Graphics/Tilesets/QA route atlas.png"
        raw=png(b"\x00\xff\x00")
        self.assertEqual(len(raw),len(self.b[path]))
        self.assertEqual(raw[:33],self.b[path][:33])
        self.b[path]=raw
        with self.assertRaisesRegex(ValueError,"changed owned mount file"):
            bind_destination(self.t,self.b)

    def test_missing_autotile_private_scope(self):
        self.t["files"].pop("Graphics/Autotiles/QA water.png")
        with self.assertRaisesRegex(ValueError,"Autotiles"):
            bind_destination(self.t,self.b)

    def test_unsafe_tileset_name_never_resolves(self):
        self.tiles.attrs["@tileset_name"]=b".."+bytes([92])+b"old"
        self.rewrite_private(TILESETS,wire({1035:self.tiles}))
        with self.assertRaisesRegex(ValueError,"unsafe asset name"):
            bind_destination(self.t,self.b)

    def test_same_number_but_old_atlas_rejected(self):
        self.e["continued"]["route_asset_identity"]["atlas"]="Graphics/Tilesets/604.png"
        with self.assertRaisesRegex(ValueError,"loaded tileset"):
            verify_pair(self.dst,self.launch,self.e)

    def test_scene_map_is_not_rebuilt_factory_map(self):
        self.e["continued"]["scene_map_is_factory_map"]=False
        with self.assertRaisesRegex(ValueError,"active mounted factory"):
            verify_pair(self.dst,self.launch,self.e)

    def test_inactive_legacy_neighbor_is_rejected(self):
        self.e["continued"]["cached_factory_ids"].append(604)
        with self.assertRaisesRegex(ValueError,"legacy or foreign"):
            verify_pair(self.dst,self.launch,self.e)

    def test_duplicate_or_wrong_loader_and_renderer(self):
        for key,value in (("launch_id",self.launch["fresh_id"]),("loader","new_game"),("renderer","0"*64)):
            copy=deepcopy(self.e)
            copy["continued"][key]=value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,"wrong fresh/Continue"):
                verify_pair(self.dst,self.launch,copy)

    def test_foreign_nonce_scope_and_profile_refused(self):
        for key,value in (("nonce","0"*32),("scope_digest","0"*64),("core","0"*40)):
            copy=deepcopy(self.e)
            copy[key]=value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,"cross-mount"):
                verify_pair(self.dst,self.launch,copy)
        self.launch["lab_scope"]="user-save"
        with self.assertRaisesRegex(ValueError,"not two private synthetic"):
            verify_pair(self.dst,self.launch,self.e)

    def test_source_payload_or_rollback_change(self):
        for key in ("source_after","payload_after","rollback_after"):
            copy=deepcopy(self.e)
            copy["synthetic_slot"][key]=sha256(key.encode()).hexdigest()
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,"rollback bytes changed"):
                verify_pair(self.dst,self.launch,copy)


if __name__ == "__main__":
    test=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Evidence))
    if not test.wasSuccessful():
        raise SystemExit(1)
    print(MARKER, "cases="+str(test.testsRun), "native=false pixels=false user_save=false")
