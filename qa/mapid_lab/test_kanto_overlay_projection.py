import unittest
from kanto_overlay_projection import inspect_commands,typed
from server.ruby_marshal import RubyObject

class OverlayTest(unittest.TestCase):
    def test_typed_resolution_is_profile_dependent(self):
        self.assertEqual(typed(604,{604:347},{1}),347)
        self.assertEqual(typed(1,{604:347},{1}),1)
        with self.assertRaises(ValueError):
            typed(604,{},set())
        with self.assertRaises(ValueError):
            typed(True,{604:347},{1})

    def test_transfer_keeps_position_and_script_is_only_inventoried(self):
        def obj(**kw):
            return RubyObject("fixture",{"@"+key:val for key,val in kw.items()})
        m=obj(events={1:obj(pages=[obj(list=[
            obj(code=201,parameters=[0,604,12,9,2,0]),
            obj(code=201,parameters=[0,999,12,9,2,0]),
            obj(code=201,parameters=[1,3,4,5,0,0]),
            obj(code=355,parameters=[b"my_callback(604)"])])])})
        transfers,pending,scripted=inspect_commands(5,m,{604:347},{1})
        self.assertEqual(transfers,[{"at":[5,1,1,1],"old":604,"new":347,"params":[12,9,2,0]}])
        self.assertEqual([x["kind"] for x in pending],["target-without-owner","variable-or-untyped-transfer"])
        self.assertEqual(scripted,[{"at":[5,1,1,4],"command":355}])
        self.assertEqual(m.attrs["@events"][1].attrs["@pages"][0].attrs["@list"][0].attrs["@parameters"][1],604)
