import unittest

from qa.unified_campaign.windows_reference_scan import part
from qa.unified_campaign.johto_mapping import RemapBlocked
from server.ruby_marshal import RubyObject


def cmd(code, *args):
    return RubyObject("RPG::EventCommand",{"@code":code,"@parameters":list(args)})


class ReadOnlyReferenceTest(unittest.TestCase):
    def test_real_type_201_keeps_only_mapid_not_coordinates_or_variables(self):
        seen, blocked = [],[]
        part([cmd(201,0,3,604,610,2,0),cmd(201,1,605,606,607,0,0),
              cmd(202,2,604,608,0),cmd(355,b"literal 999"),cmd(0)],"Map001/event1/page1",
             lambda *r:seen.append(r),lambda *r:blocked.append(r))
        self.assertEqual(seen,[("direct_transfer",3,"Map001/event1/page1/command1")])
        self.assertEqual([x[0] for x in blocked],["variable_transfer","ruby_script_unreviewed"])
        self.assertNotIn("literal",str(blocked))

    def test_unknown_opaque_and_bad_mapid_never_pass_as_known(self):
        seen, blocked = [],[]
        part([cmd(201,0,1000,2,3,2,0),cmd(201,0,1),cmd(333,300)],"map",
             lambda *r:seen.append(r),lambda *r:blocked.append(r))
        self.assertEqual(seen,[])
        self.assertEqual([x[0] for x in blocked],["transfer_target_outside_namespace",
                                                  "malformed_transfer","unknown_event_command"])
        with self.assertRaises(RemapBlocked):
            part([object()],"map",lambda *r:None,lambda *r:None)
