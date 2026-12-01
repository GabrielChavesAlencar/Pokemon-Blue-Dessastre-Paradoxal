import unittest

from qa.unified_campaign.windows_native_references import compiled_edges, read_pbs


class WindowsReferenceLayersTest(unittest.TestCase):
    def test_pbs_comments_and_terrain_numbers_are_not_map_ids(self):
        read, issues=[],[]
        record=lambda *x:read.append(x[:2])
        unresolved=lambda *x:issues.append(x[0])
        self.assertEqual(read_pbs(b"# 602,N,0,610,S,0\r\n4,North,7,5,South,9\r\n",
                                  "map_connections.txt",record,unresolved),1)
        self.assertEqual(read,[("pbs_connection_endpoint",4),("pbs_connection_endpoint",5)])
        read.clear()
        self.assertEqual(read_pbs(b"[6]\nMapPosition = 0,604,621\nHealingSpot = 9,604,621\nDiveMap = 21\n",
                                  "map_metadata.txt",record,unresolved),1)
        self.assertEqual(read,[("pbs_metadata_section",6),("pbs_healing_map",9),("pbs_dive_map",21)])
        self.assertEqual(issues,[])

    def test_compiled_connections_require_opposite_native_directions(self):
        read, issues=[],[]
        compiled_edges([[7,b"E",604,8,b"W",605],[7,b"E",0,9,b"N",0],[7,1,0,9,2,0]],
                       "data",lambda *r:read.append(r[:2]),lambda *r:issues.append(r[0]))
        self.assertEqual(read,[("compiled_connection_endpoint",7),("compiled_connection_endpoint",8)])
        self.assertEqual(issues,["unrecognized_compiled_connection"]*2)
