import json
import unittest
from kanto_remap_audit import ARCHIVE_SHA, CANDIDATES, ROOT, identity, stock_ids, STOCK_REV

class KantoRemapTest(unittest.TestCase):
    def setUp(self):
        self.catalogue=json.loads((ROOT/"data/regions/kanto-source.json").read_text(encoding="utf-8"))
        self.reg={"maps":{},"quarantine":{}}
        self.base=set(range(69,276))

    def test_stable_semantic_ids_exclude_legacy_neighbors(self):
        keys, ids=identity(self.catalogue,self.base,self.reg)
        shuffled=dict(self.catalogue,maps=dict(reversed(list(self.catalogue["maps"].items()))))
        self.assertEqual((keys,ids),identity(shuffled,self.base,self.reg))
        self.assertEqual(keys[86],"kanto:frlg:route_9")
        self.assertEqual(len(ids),178)
        self.assertEqual(len(set(ids.values())),178)
        self.assertFalse(set(ids.values()) & (self.base|set(range(452,596))|set(range(600,1000))|{0}))
        self.assertEqual(set(ids.values()),set(CANDIDATES[:-2]))

    def test_quarantine_exhaustion_blocks_without_expanding(self):
        self.reg["quarantine"]={str(i):{} for i in (276,277,278)}
        with self.assertRaisesRegex(ValueError,"Não há espaço"):
            identity(self.catalogue,self.base,self.reg)

    def test_catalog_duplicate_and_stale_archive_fail(self):
        for data in (dict(self.catalogue,sha256="0"*len(ARCHIVE_SHA)),
                     dict(self.catalogue,maps=dict.fromkeys(self.catalogue["maps"],"SAME"))):
            with self.assertRaises(ValueError):
                identity(data,self.base,self.reg)

    def test_existing_reservation_is_immutable(self):
        self.reg["maps"]={"kanto:frlg:route_9":{"id":596,"state":"reserved"}}
        self.assertEqual(identity(self.catalogue,self.base,self.reg)[1][86],596)
        self.reg["maps"]["kanto:frlg:route_9"]["id"]=604
        with self.assertRaisesRegex(ValueError,"Reserva"):
            identity(self.catalogue,self.base,self.reg)

    def test_donor_census_is_required(self):
        d={"marker":"MAPID_W00_BASELINE_OK","donor":{"commit":STOCK_REV,"count":207,
           "highest_id":275,"maps":[{"id":i} for i in sorted(self.base)]}}
        self.assertEqual(stock_ids(d),self.base)
        d["donor"]["maps"][-1]["id"]=276
        with self.assertRaises(ValueError):
            stock_ids(d)

if __name__=="__main__":
    unittest.main()
