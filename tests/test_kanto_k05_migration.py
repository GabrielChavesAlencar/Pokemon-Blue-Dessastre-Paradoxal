import copy
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts/regions"))
from audit import json_file
from k05_contract import MAPS, SLOTS, predecessor_sets, scoped_connection
from k05_migration import merge_pre_vermilion_events, merge_vermilion, predecessor_edits
from pilot import command, RubyObject
from vermilion_interiors import DOORS
from unittest.mock import patch
from k04_corridor import published_destinations as rock
from k05_promotion import verify_plan


class KantoK05MigrationTests(unittest.TestCase):
    def prepare(self):
        base={sid for sid in json_file(ROOT/"data/regions/kanto-source.json")["maps"] if int(sid) not in MAPS}
        new={sid:300+i for i,sid in enumerate(sorted(base))}
        new.update(rock())
        new.update({str(i):v for i,v in SLOTS.items()})
        return new

    def test_exact_skip_paths(self):
        new=self.prepare()
        eligible=predecessor_sets(new)
        expected={152:{18,21,39,64,72,75},156:{18,21},160:{21},165:set()}
        for size,sids in eligible.items():
            mapping={i:new[i] for i in sids}
            self.assertEqual(predecessor_edits(mapping,new),expected[size])
            for key in sorted(mapping):
                with self.subTest(size=size,drift=key):
                    drift={**mapping,key:999}
                    with self.assertRaises(ValueError):
                        predecessor_edits(drift,new)
        self.assertEqual(set(eligible),set(expected))

    def test_vermilion_requires_exact_eight_source_transfers(self):
        def door(eid,xy,dest,landing):
            return RubyObject("RPG::Event",{"@id":eid,"@x":xy[0],"@y":xy[1],"@pages":[
                RubyObject("RPG::Event::Page",{"@trigger":1,"@list":[
                    command(201,0,dest,*landing,2,0),command(0)]})]})
        def map_(ev):
            return RubyObject("RPG::Map",{"@events":ev})
        mapping={str(i):i+350 for i in [64,*DOORS]}
        other=object()
        old=map_({9:other})
        new={9:object()}
        indoors={}
        for sid,(eid,xy,landing,rid,rxy,back) in DOORS.items():
            new[eid]=door(eid,xy,mapping[str(sid)],landing)
            indoors[f"Map{mapping[str(sid)]:03}.rxdata"]=map_({rid:door(rid,rxy,mapping["64"],back)})
        previous=dict(old.attrs["@events"])
        with patch("k05_migration.load",side_effect=lambda path:indoors[path.name]):
            merge_vermilion(old,map_(new),mapping,Path("."))
            self.assertIs(old.attrs["@events"][9],other)
            self.assertEqual(set(old.attrs["@events"]),set(new))
            old=map_(dict(previous))
            spurious=next(iter(DOORS.values()))[0]
            with self.assertRaises(ValueError):
                merge_vermilion(map_({**previous,spurious:object()}),map_(new),mapping,Path("."))
            sid=next(iter(DOORS))
            event=indoors[f"Map{mapping[str(sid)]:03}.rxdata"].attrs["@events"][DOORS[sid][3]]
            event.attrs["@pages"][0].attrs["@list"][0].attrs["@parameters"][1]=999
            with self.assertRaises(ValueError):
                merge_vermilion(old,map_(new),mapping,Path("."))
            self.assertEqual(old.attrs["@events"],previous)

    def test_cerulean_police_native_dialogue_respects_page_order(self):
        def obj(kind, attrs):
            return RubyObject(kind, attrs)
        def page(text, switched):
            return obj("RPG::Event::Page", {
                "@trigger": 0, "@through": text is None,
                "@condition": obj("RPG::Event::Page::Condition", {
                    "@self_switch_valid": switched, "@self_switch_ch": b"A"}),
                "@graphic": obj("RPG::Event::Page::Graphic", {
                    "@character_name": b"police" if text else b""}),
                "@list": [command(101,text.encode("utf8")),command(0)] if text else [command(0)],
            })
        messages = {13:"A Equipe Rocket roubou esta casa. Estamos investigando.",
                    25:"Pode passar. A investigação continua."}
        foreign = object()
        def map_(ev):
            return obj("RPG::Map", {"@events":ev})
        new = {44:object()}
        for eid, text in messages.items():
            pages = [page(text,False),page(None,True)] if eid==13 else [page(None,False),page(text,True)]
            new[eid] = obj("RPG::Event", {"@id":eid,"@name":b"Police","@x":eid,"@y":16,"@pages":pages})
        previous = {eid:copy.deepcopy(new[eid]) for eid in messages}
        previous[44] = foreign
        old = map_(dict(previous))
        invalid = copy.deepcopy(new)
        invalid[25].attrs["@pages"].reverse()
        with self.assertRaisesRegex(ValueError, "39/25"):
            merge_pre_vermilion_events(39,old,map_(invalid))
        self.assertEqual(old.attrs["@events"],previous)
        merge_pre_vermilion_events(39,old,map_(new))
        self.assertIs(old.attrs["@events"][25],new[25])
        self.assertIs(old.attrs["@events"][44],foreign)

    def test_reject_any_lavender_shortcut(self):
        self.assertTrue(scoped_connection(86,"South",0,87,"North",0))
        self.assertTrue(scoped_connection(93,"North",0,87,"South",0))
        for out in (79,86,107,83):
            self.assertFalse(scoped_connection(93,"West",0,out,"East",0))
        self.assertFalse(scoped_connection(87,"South",0,93,"North",0))
        native={int(k):v for k,v in self.prepare().items()}
        verify_plan(native,{"connections":[[609,"North",0,605,"South",0]]})
        with self.assertRaises(ValueError):
            verify_plan(native,{"connections":[[609,"West",0,604,"East",0]]})
