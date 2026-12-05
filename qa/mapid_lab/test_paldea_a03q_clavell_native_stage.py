import types
import unittest
from unittest.mock import patch
import paldea_a03q_clavell_native_stage as n
import paldea_cabo_poco_native as native


class ParkedClavell(unittest.TestCase):
    def test_checkout_branch_cannot_opt_into_other_heavy_fixture(self):
        env={"GITHUB_ACTIONS":"true","GITHUB_REPOSITORY":native.PILOT_REPOSITORY,
             "RUNNER_ENVIRONMENT":"github-hosted","GITHUB_REF":n.BRANCH}
        with patch.object(native,"os",types.SimpleNamespace(name="nt",getenv=env.get)):
            self.assertFalse(native.kanto_prepare_runner())
            self.assertFalse(native.kanto_prepare_runner(allow_first_mom=True))
            self.assertTrue(native.kanto_prepare_runner(allow_clavell=True))
            env["RUNNER_ENVIRONMENT"]="self-hosted"
            self.assertFalse(native.kanto_prepare_runner(allow_clavell=True))
            env["RUNNER_ENVIRONMENT"]="github-hosted"
            env["GITHUB_REPOSITORY"]="other/repo"
            self.assertFalse(native.kanto_prepare_runner(allow_clavell=True))

    def test_wire_only_accepts_order_and_exact_report(self):
        self.assertIn('load "Data/paldea_a03q_clavell_native_boot.rb"',n.DISPATCH)
        self.assertTrue(n.DISPATCH.endswith("PaldeaA03pFirstMomBoot.run"))
        k="b"*24
        want=[k,n.MARKER,"29","14","1","2","451,452","2 Use","no save or state mutation",
              "[v21.1 Hotfixes] Misc bug fixes.rb:636","Section088:641"]
        good=("\n".join(want)+"\n").encode()
        self.assertEqual(n.verify_witness(good,k)["ordinary_steps"],43)
        for bad in (good.replace(b"451,452",b"452,451"),good.replace(b"2 Use",b"1 Use"),
                    good.replace(b"14",b"8",1),good.replace(b"no save",b"save")):
            with self.assertRaisesRegex(ValueError,"exact nonce-bound sequential"):
                n.verify_witness(bad,k)
        print("MAPID_PALDEA_A03Q_CLAVELL_NATIVE_DRAFT_SOURCE_OK")


if __name__=="__main__":
    unittest.main()
