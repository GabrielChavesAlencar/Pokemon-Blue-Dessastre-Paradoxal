import unittest
from kanto_remap_geometry import new_map, verify_index
from server.ruby_marshal import RubyData,RubyObject

class KantoGeometryTest(unittest.TestCase):
    def test_excludes_runtime_content_without_mutating_input(self):
        src=RubyObject("RPG::Map",{"@data":RubyData("Table",b"tiles"),
                       "@tileset_id":17,"@events":{1:"original"},"@encounter_list":[1],
                       "@autoplay_bgm":True,"@autoplay_bgs":True,
                       "@bgm":RubyObject("RPG::AudioFile",{"@name":b"theme"}),
                       "@bgs":RubyObject("RPG::AudioFile",{"@name":b"waves"})})
        m=new_map(src)
        self.assertEqual(m.attrs["@data"],src.attrs["@data"])
        self.assertEqual(m.attrs["@tileset_id"],17)
        self.assertEqual(m.attrs["@events"],{})
        self.assertEqual(m.attrs["@encounter_list"],[])
        self.assertEqual(m.attrs["@bgm"].attrs["@name"],b"")
        self.assertEqual(src.attrs["@events"],{1:"original"})
        self.assertEqual(src.attrs["@bgm"].attrs["@name"],b"theme")

    def test_index_requires_closed_acyclic_unique_destinations(self):
        info=lambda p:RubyObject("RPG::MapInfo",{"@parent_id":p})
        verify_index({350:info(351),351:info(0)},{3:350,4:351})
        for bad in (350,999):
            with self.assertRaises(ValueError):
                verify_index({350:info(351),351:info(bad)},{3:350,4:351})
        with self.assertRaises(ValueError):
            verify_index({350:info(0)},{3:350,4:350})
