from copy import deepcopy
import unittest

import galar_b02c_wild_area_corridor as c


class DetachedCorridor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=c.read("galar_b02c_wild_area_corridor.json")
        cls.layouts={mid:c.read(name) for mid,name in c.SOURCES.items()}
        cls.base={mid:mod.wrap_map(mod.geometry(cls.layouts[mid])[0],1) for mid,mod in c.MODULES.items()}

    def test_only_six_exact_layer0_edits_and_one_reciprocal_route(self):
        out,proof=c.project(self.plan,self.layouts,self.base)
        self.assertEqual(tuple(out),c.IDS)
        self.assertEqual(proof["before_sha256"],c.LOCKED_SLOT1)
        self.assertEqual((proof["outbound_steps"],proof["return_steps"],proof["closed_caps"]),(159,159,20))
        self.assertEqual(proof["after_sha256"],{
            7002:"7c08d2acfb5adfbcac18fb42dfdc46d98506225089acbc6b47892ed6ee5b8e94",
            7038:"787d65780569164237098d625e693f98bd1ca124a7061e7a49a23b0678f4c18e",
            7039:"9c7ffd122f5f5412007f9c07ca42381b89464468ba108a8c07eaeed6a69cc37f",
            7042:"69efc7517b0ff42d68c31046f63a4a5544f61b7791d8d5ff12c59e59e20b76a8",
        })
        self.assertEqual((proof["production_links"],proof["active_elevators"]),(0,0))
        self.assertFalse(proof["native"] or proof["station_open"] or proof["saves_changed"])

    def test_scope_and_train_stay_locked(self):
        for changes in ({"enabled_in_product":True},{"scratch_only":False},
                        {"activate":{**self.plan["activate"],"trains":True}}):
            plan={**self.plan,**changes}
            with self.assertRaisesRegex(ValueError,"unreviewed seam"):
                c.project(plan,self.layouts,self.base)

    def test_reject_reversal_or_extra_neighbor(self):
        plan=deepcopy(self.plan)
        plan["records"][1][1]="S"
        with self.assertRaisesRegex(ValueError,"unreviewed seam"):
            c.project(plan,self.layouts,self.base)
        plan=deepcopy(self.plan)
        plan["records"].append([7042,"N",33,7047,"S",15])
        with self.assertRaisesRegex(ValueError,"unreviewed seam"):
            c.project(plan,self.layouts,self.base)

    def test_reject_expanding_opening_to_original_five_width(self):
        plan=deepcopy(self.plan)
        plan["keep_closed"].remove([7038,14,0])
        with self.assertRaisesRegex(ValueError,"unreviewed seam"):
            c.project(plan,self.layouts,self.base)

    def test_refuse_missing_extra_or_changed_sealed_binary(self):
        for b in ({mid:raw for mid,raw in self.base.items() if mid!=7002},
                  {**self.base,7013:self.base[7002]}):
            with self.assertRaisesRegex(ValueError,"missing map or scope"):
                c.project(self.plan,self.layouts,b)
        mod=c.MODULES[7038]
        cells,by=mod.geometry(self.layouts[7038])
        cells[28+12*mod.SIZE[0]]=385
        with self.assertRaisesRegex(ValueError,"sealed map bytes changed"):
            c.project(self.plan,self.layouts,{**self.base,7038:mod.wrap_map(cells,1)})

    def test_refuse_unreviewed_layout_even_if_raw_serialization_matches(self):
        draws=deepcopy(self.layouts)
        row=draws[7038]["rows"][12]
        draws[7038]["rows"][12]=row[:28]+"Q"+row[29:]
        mod=c.MODULES[7038]
        cells,_=mod.geometry(draws[7038])
        with self.assertRaisesRegex(ValueError,"independently green canonical hash"):
            c.project(self.plan,draws,{**self.base,7038:mod.wrap_map(cells,1)})

    def test_refuse_divergent_palette_slot(self):
        mod=c.MODULES[7038]
        cells,_=mod.geometry(self.layouts[7038])
        with self.assertRaisesRegex(ValueError,"changed its actual Kanto palette"):
            c.project(self.plan,self.layouts,{**self.base,7038:mod.wrap_map(cells,2)})


if __name__=="__main__":
    unittest.main(verbosity=2)
