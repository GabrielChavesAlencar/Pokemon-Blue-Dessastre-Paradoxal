from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from qa.mapid_lab import unova_windows_trial_source as s
from qa.mapid_lab.unova_windows_trial_scope import OPTION, baseline
from scripts.regions.stage import serialize
from server.ruby_marshal import RubyObject


class TestWindowsTrialSource(TestCase):
    def fixture(self):
        ids=baseline(Path.cwd())
        rows={m:RubyObject("RPG::MapInfo",{"@order":m}) for m in sorted(ids)}
        idx=serialize(rows,("RPG::MapInfo",))
        draft={s.INDEX:serialize(rows|{4078:RubyObject("RPG::MapInfo",{"@order":4078})},("RPG::MapInfo",))}
        draft.update({s.TILESETS:b"fixture tiles",s.TOWN:b"fixture town",s.HOUSE:b"fixture house"})
        names=[f"Data/Map{m:03}.rxdata" for m in sorted(ids)]+[s.INDEX,s.TILESETS]
        png=b"\x89PNG\r\n\x1a\nfixture, not FRLG"
        report=dict(old_index_sha256=s.dg(idx),changed_sha256={k:s.dg(v) for k,v in draft.items()},
                    baseline_maps=991,candidate_maps=992,native_tested=False,new_scripts=0,route_4047_mounted=False,
                    candidate_world_keys_sha256=s.dg(",".join(map(str,sorted(ids|{4078}))).encode()),
                    asset=dict(source_member=s.SOURCE_PNG,target=s.PALETTE,sha256=s.dg(png),bundled=False))
        return idx,draft,report,png,names

    def test_source_only_scope_and_refusal_of_unreviewed_or_conflicting_edits(self):
        idx,b,rep,png,paths=self.fixture()
        with patch.object(s,"PIN",s.dg(png)):
            candidate,scope=s.seal_source_delta(idx,b,rep,png,paths,opt_in=OPTION)
            self.assertEqual(set(candidate),s.BUNDLE|{s.PALETTE})
            self.assertTrue(scope.native_compilation_required)
            self.assertFalse(scope.campaign_available)
            for values in [(idx,b|{"Data/Map4047.rxdata":b"not allowed"},rep,png,paths),
                           (idx,b,rep,png,paths+[s.HOUSE.lower()]),
                           (idx,b,rep,png,paths+[s.TOWN.lower()]),
                           (idx,b,rep,png+b"x",paths),
                           (idx,b,rep|{"native_tested":True},png,paths)]:
                with self.assertRaises(ValueError):
                    s.seal_source_delta(*values,opt_in=OPTION)
