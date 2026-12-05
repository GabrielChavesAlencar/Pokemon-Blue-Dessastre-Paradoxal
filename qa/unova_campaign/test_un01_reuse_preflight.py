import json
import unittest

from source_inventory import ROOT, CANDIDATE, REGISTRY
from un01_reuse_preflight import MATRIX, audit

class ProvisionalArtScope(unittest.TestCase):
    def altered(self,path,edit):
        def read(key):
            data=(ROOT/key).read_bytes()
            if key!=path:
                return data
            doc=json.loads(data)
            edit(doc)
            return json.dumps(doc).encode()
        return read

    def test_green_source_only(self):
        out=audit()
        self.assertEqual(out["exact_reference_assets"],10)
        self.assertEqual(out["asset_rights_verified"],0)
        self.assertFalse(out["can_install"])
        self.assertTrue(out["castle_reference_only"])

    def test_rights_cannot_be_inferred(self):
        for edit in (lambda d:d.update(public_redistribution_proven=True),
                     lambda d:d["assets"][0].update(rights_evidence="only generic credits"),
                     lambda d:d["assets"][0].update(handling="BUNDLE_DONOR_FILE")):
            with self.subTest(edit=edit), self.assertRaises((ValueError, RuntimeError)):
                audit(self.altered(MATRIX,edit))

    def test_duplicate_placeholder(self):
        with self.assertRaises((ValueError, RuntimeError)):
            audit(self.altered(MATRIX,lambda d:d["assets"].append(d["assets"][0])))

    def test_no_castle_promotion(self):
        with self.assertRaises((ValueError, RuntimeError)):
            audit(self.altered(CANDIDATE,lambda d:next(row for row in d["maps"] if row["id"]==4040).update(source="authored_opening")))

    def test_no_new_house_reservation(self):
        with self.assertRaises((ValueError, RuntimeError)):
            audit(self.altered(REGISTRY,lambda d:d["maps"].update({"unova:bianca:fixture":{"id":4078}})))
