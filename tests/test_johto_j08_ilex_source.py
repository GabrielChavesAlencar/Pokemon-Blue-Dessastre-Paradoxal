"""Compile existing Ilex and Route 34 source together; never mount generated objects."""
import copy
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/regions"))
from build_johto_events import command
from johto_authored_ilex import KIMONO_POINT, SYMBOL, build as build_ilex
from johto_authored_well import TownLanding
from johto_route34 import ENCOUNTERS, ROUTE34_SYMBOL, build as build_route34
from server.ruby_marshal import RubyData, RubyObject


def table(values):
    n = len(values)
    return RubyData("Table", struct.pack("<5I", 1, n, 1, 1, n) + struct.pack(f"<{n}H", *values))


def fixture(with_guide):
    template = RubyObject("RPG::Map", {"@tileset_id": 1, "@events": {}, "@width": 20, "@height": 20})
    flags = [0] * 400
    flags[385] = 15
    tileset = RubyObject("RPG::Tileset", {"@id": 1, "@passages": table(flags), "@priorities": table([0] * 400)})
    sprites = frozenset({"Woodcutter", "Bird", "Tree", "Guide", "Tutor", "Gina"})
    pile = build_ilex(template=template, tileset=tileset, floor=384, wall=385, twig_tile=386,
                      reserved_binding={SYMBOL: 990}, occupied_ids=frozenset({603, 634}),
                      azalea_return=TownLanding(603, 2, 4, 2), route34_return=TownLanding(634, 10, 11, 8),
                      woodcutter_sprite="Woodcutter", bird_sprite="Bird", tree_sprite="Tree",
                      installed_character_names=sprites, headbutt_tutor_sprite="Tutor",
                      kimono_guide_sprite="Guide" if with_guide else None)
    kwargs = dict(stage_row={"symbol": ROUTE34_SYMBOL, "source_id":113, "destination_id":634},
                  route34=copy.deepcopy(template), ilex=pile, native_pbs={}, overlay_pbs={},
                  gina_sprite="Gina", installed_character_names=sprites)
    events = {ev.attrs["@name"]: ev.attrs for ev in pile["maps"][990].attrs["@events"].values()}
    return kwargs, events


class JohtoJ08IlexSourceTests(unittest.TestCase):
    def test_actual_optional_kimono_and_headbutt_producers_keep_same_reciprocal_doors(self):
        artifacts = []
        for guide in (False, True):
            kwargs, events = fixture(guide)
            outbound = events[b"JH_ILEX_TO_ROUTE34"]["@pages"][0].attrs["@list"][0].attrs["@parameters"][0]
            tutor = events[b"JH_ILEX_HEADBUTT_TUTOR"]
            self.assertEqual(tutor["@pages"][0].attrs["@list"][0].attrs["@parameters"],
                             [f"BlueJohtoIlexAuthored.headbutt_tutor(990,{tutor['@id']},2,13)".encode("ascii")])
            if guide:
                actor = events[b"JH_ILEX_KIMONO_GUIDE"]
                tail = f",{actor['@id']},{KIMONO_POINT[0]},{KIMONO_POINT[1]}".encode("ascii")
            else:
                tail = b""
            self.assertEqual(outbound, b"BlueJohtoIlexAuthored.exit_north(990,634,10,11,8" + tail + b")")
            artifacts.append(build_route34(**kwargs))
        self.assertEqual(artifacts[0]["files"], artifacts[1]["files"])
        self.assertIn(b"[634]", artifacts[0]["files"][ENCOUNTERS])
        self.assertEqual(artifacts[0]["gina_event_name"], "JH_ROUTE34_GINA")

    def test_ambiguous_sidecar_or_extra_transfer_is_rejected(self):
        for kind in ("observer", "actor", "extra_op", "wrong_reverse"):
            with self.subTest(kind=kind):
                kwargs, events = fixture(True)
                page = events[b"JH_ILEX_TO_ROUTE34"]["@pages"][0]
                if kind == "observer":
                    page.attrs["@list"][0].attrs["@parameters"][0] = b"BlueJohtoIlexAuthored.exit_north(990,634,10,11,8,1,11,4)"
                elif kind == "actor":
                    events[b"JH_ILEX_KIMONO_GUIDE"]["@x"] += 1
                elif kind == "extra_op":
                    page.attrs["@list"].insert(1, command(201, 0, 634, 5, 6, 2, 0))
                else:
                    kwargs["ilex"]["route34_entrance_page"].attrs["@trigger"] = 0
                with self.assertRaisesRegex(ValueError, "Observador Kimono|portas recíprocas"):
                    build_route34(**kwargs)
