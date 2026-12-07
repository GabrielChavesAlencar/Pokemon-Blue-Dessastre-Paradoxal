"""Synthetic wire and Ruby-produced receipts; never opens a save file."""

import subprocess
import unittest
from hashlib import sha256

from qa.mapid_lab.android_m03_inert_save_receipt import (
    MAX_BYTES,
    ReceiptError,
    cold_continue_receipts,
    save_receipt,
)
from server.ruby_marshal import integer


def sym(s):
    raw = s.encode("ascii")
    return b":" + integer(len(raw)) + raw


def string(raw):
    return b'"' + integer(len(raw)) + raw


def n(v):
    return b"i" + integer(v)


def seq(*items):
    return b"[" + integer(len(items)) + b"".join(items)


def pairs(tag, items):
    return tag + integer(len(items)) + b"".join(k + v for k, v in items)


def h(*items):
    return pairs(b"{", items)


def obj(name, *items):
    return b"o" + sym(name) + integer(len(items)) + b"".join(sym(k) + v for k, v in items)


def fixture(*, map_id=10000, x=5, y=6, flag=b"T", count=1, sessions=1, direction=8,
            switch_key=None, extra_keys=(), extra_switches=(), player_x=None, extras=(),
            index=1, duplicate_ivars=(), map_name="Game_Map"):
    if switch_key is None:
        switch_key = seq(n(10000), n(3), string(b"A"))
    player = obj("Game_Player", ("@x", n(x) if player_x is None else player_x),
                 ("@y", n(y)), ("@direction", n(direction)), *duplicate_ivars)
    # A stale/inactive map must not substitute for the selected map.
    maps = seq(obj("Game_Map", ("@map_id", n(9999))), obj(map_name, ("@map_id", n(map_id))))
    switches = obj("Game_SelfSwitches", ("@data", h((switch_key, flag), *extra_switches)))
    return b"\x04\x08" + h(
        *extras,
        (sym("game_system"), obj("Game_System", ("@save_count", n(count)))),
        (sym("self_switches"), switches),
        (sym("map_factory"), obj("PokemonMapFactory", ("@maps", maps), ("@mapIndex", n(index)))),
        (sym("game_player"), player),
        (sym("stats"), obj("GameStats", ("@play_sessions", n(sessions)))),
        *extra_keys,
    )


def verify(before, after, **observed):
    expected = {
        "observed_initial_sha256": sha256(before).hexdigest(),
        "observed_resumed_sha256": sha256(after).hexdigest(),
    }
    return cold_continue_receipts(before, after, **(expected | observed))


RUBY_FIXTURE = '''
def object(name, values)
  c = Object.const_defined?(name) ? Object.const_get(name) : Object.const_set(name, Class.new)
  o = c.new
  values.each { |key, value| o.instance_variable_set(key, value) }
  o
end
n = Integer(ARGV.fetch(0))
tree_key = [10000, 3, "A"]
system = object("Game_System", {:@save_count => n})
switches = object("Game_SelfSwitches", {:@data => {[9999, 2, "C"] => false, tree_key => true}})
old_map = object("Game_Map", {:@map_id => 9999})
map = object("Game_Map", {:@map_id => 10000, :@scenario => tree_key[2]})
factory = object("PokemonMapFactory", {:@maps => [old_map, map], :@mapIndex => 1})
player = object("Game_Player", {:@x => 5, :@y => 6, :@direction => 8, :@linked_map => map})
stats = object("GameStats", {:@play_sessions => n})
raw = {stale: Hash.new("default").merge({[8, 1, :B] => [true]}),
       game_system: system, self_switches: switches, map_factory: factory,
       game_player: player, stats: stats}
case ARGV[1]
when "alias-player" then raw = {decoy_object: player}.merge(raw)
when "alias-tree-string" then raw = {decoy_string: tree_key[2]}.merge(raw)
when "alias-tree-array" then raw = {decoy_array: tree_key}.merge(raw)
end
STDOUT.binmode
STDOUT.write(Marshal.dump(raw))
'''


class InertReceiptTest(unittest.TestCase):
    def test_positive_and_digests(self):
        a, b = verify(fixture(), fixture(count=2, sessions=2))
        self.assertEqual((a.map_id, a.x, a.y, a.direction, a.tree_event_3_a), (10000, 5, 6, 8, True))
        self.assertEqual((a.save_count, a.play_sessions, b.save_count, b.play_sessions), (1, 1, 2, 2))
        self.assertRegex(a.sha256, r"^[0-9a-f]{64}$")
        self.assertNotEqual(a.sha256, b.sha256)

    def test_expected_hard_failures(self):
        bad = (
            dict(map_id=9999), dict(x=4), dict(y=5), dict(flag=b"F"), dict(flag=n(1)),
            dict(switch_key=seq(n(9999), n(3), string(b"A"))),
            dict(switch_key=seq(n(10000), n(3), sym("A"))),
            dict(extra_switches=((seq(n(10000), n(3), string(b"A")), b"F"),)),
            dict(extra_keys=((sym("stats"), b"0"),)),
            dict(extra_keys=((string(b"stats"), b"0"),)),
            dict(player_x=b"T"), dict(duplicate_ivars=(("@x", n(5)),)),
            dict(map_name="Rogue_Map"), dict(index=-1), dict(index=2), dict(direction=0),
        )
        for kwargs in bad:
            with self.subTest(kwargs=kwargs), self.assertRaises(ReceiptError):
                save_receipt(fixture(**kwargs))

    def test_truncation_trailing_oversize_and_bounds(self):
        raw = fixture()
        variants = [b"", raw + b"T", b"\x04\x08@" + integer(1),
                    b"\x04\x08" + b"T" * MAX_BYTES, bytearray(raw)]
        variants += [raw[:end] for end in range(len(raw))]
        variants += [b"\x04\x08" + (b"[" + integer(1)) * 100 + b"T"]
        for snap in variants:
            with self.assertRaises(ReceiptError):
                save_receipt(snap)

    def test_wrong_digest_replay_and_counter_mismatches(self):
        first = fixture()
        second = fixture(count=2, sessions=2)
        with self.assertRaises(ReceiptError):
            verify(first, second, observed_initial_sha256="0" * 64)
        with self.assertRaises(ReceiptError):
            verify(first, second, observed_resumed_sha256="\u20ac" * 64)
        for a, b in ((first, first), (second, first), (first, fixture(count=3, sessions=2)),
                     (first, fixture(count=2, sessions=1)), (first, fixture(count=2, sessions=2, direction=6))):
            with self.assertRaises(ReceiptError):
                verify(a, b)

    @staticmethod
    def ruby_fixture(counter, mode="normal"):
        return subprocess.run(
            ["ruby", "--disable-gems", "-e", RUBY_FIXTURE, str(counter), mode],
            check=True, capture_output=True, timeout=10,
        ).stdout

    def test_real_ruby_wire_with_ordinary_ignored_links(self):
        a, b = verify(self.ruby_fixture(1), self.ruby_fixture(2))
        self.assertEqual((a.play_sessions, b.play_sessions), (1, 2))

    def test_real_ruby_aliases_in_audited_fields_refused(self):
        for mode in ("alias-player", "alias-tree-string", "alias-tree-array"):
            with self.subTest(mode=mode), self.assertRaises(ReceiptError):
                save_receipt(self.ruby_fixture(1, mode))


if __name__ == "__main__":
    unittest.main()
