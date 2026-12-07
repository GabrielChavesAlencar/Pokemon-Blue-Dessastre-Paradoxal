"""Inert comparison for the three Hoenn maps reviewed by hosted Windows QA.

Nothing here runs Ruby or imports a save. Unknown Marshal constructs, hash
defaults, extensions, duplicate keys, graph/order changes and unreviewed event
edits are refused rather than discarded by a general-purpose decoder.
"""
import struct

from server.ruby_marshal import Reader, RubyData, RubyObject


HOENN_SIMPLE_DOORS = {
    "Data/Map2000.rxdata": {1: (b"HN_HouseFromLittleroot", 2004, 10, 10)},
    "Data/Map2001.rxdata": {},
    "Data/Map2004.rxdata": {1: (b"HN_StairDown", 2004, 10, 5), 2: (b"HN_StairUp", 2004, 28, 4)},
}


def check(ok, why):
    if not ok:
        raise ValueError(why)


class StrictMap(Reader):
    """Preserve object/link structure, accepting only reviewed native types."""

    def read(self, depth=0):
        tag = self.data[self.i:self.i+1]
        check(tag in (b"0", b"T", b"F", b"i", b":", b";", b"@", b'"', b"I",
                      b"[", b"{", b"o", b"u"), "unsupported Hoenn Marshal construct")
        if tag not in (b"I", b"{", b"o"):
            item = super().read(depth)
            if tag == b":":
                check(item.isascii() and "\ufffd" not in item, "unexpected Hoenn Marshal symbol")
            if tag == b"u":
                check(item.name in {"Table", "Tone", "Color", "Rect"}, "unknown Hoenn Marshal data type")
            return item

        self.nodes += 1
        check(depth <= 128 and self.nodes <= 1_000_000, "Hoenn Marshal structure limit")
        self.take(1)
        child = lambda: self.read(depth+1)
        if tag == b"I":
            # Ruby adds ASCII-compatible encoding tags on its own serialization.
            # Preserve every other tag/encoding by refusing this normalization.
            check(self.data[self.i:self.i+1] == b'"', "unsupported Hoenn Marshal instance variables")
            value = child()
            check(value.isascii() and self.count() == 1 and child() == "E" and
                  type(child()) is bool, "unsupported Hoenn Marshal string encoding")
            return value
        if tag == b"o":
            name = child()
            check(type(name) is str and name.startswith("RPG::"), "unexpected Hoenn Marshal object class")
            obj = RubyObject(name)
            self.objects.append(obj)
            values = obj.attrs
        else:
            obj = values = {}
            self.objects.append(obj)
        for _ in range(self.count()):
            key = child()
            check((type(key) is str and key.startswith("@")) if tag == b"o" else type(key) is int,
                  "unexpected Hoenn Marshal map key")
            check(key not in values, "duplicate Hoenn Marshal key")
            values[key] = child()
        return obj


def load_map(raw):
    try:
        reader = StrictMap(raw)
        obj = reader.read()
    except (IndexError, KeyError, TypeError, OverflowError, RecursionError) as exc:
        raise ValueError("malformed Hoenn Marshal map") from exc
    check(reader.i == len(raw) and type(obj) is RubyObject and obj.name == "RPG::Map",
          "unexpected Hoenn Marshal map shape")
    return obj


def equal(before, after, replacements=None):
    """Compare the exact ordered graph. Substitute only vetted command lists."""
    pending = [(before, after)]
    old_links, new_links = {}, {}
    budget = 1_000_000
    replacements = replacements or {}
    while pending:
        left, right = pending.pop()
        right = replacements.get(id(right), right)
        budget -= 1
        check(budget >= 0, "Hoenn map comparison limit")
        if type(left) is not type(right):
            return False
        if isinstance(left, (RubyObject, RubyData, list, dict)):
            a, b = id(left), id(right)
            if a in old_links or b in new_links:
                if old_links.get(a) != b or new_links.get(b) != a:
                    return False
                continue
            old_links[a], new_links[b] = b, a
        if isinstance(left, RubyObject):
            if left.name != right.name:
                return False
            # Instance variable enumeration/order is not map hash order;
            # compare metadata by names, independent of writer ordering.
            if left.attrs.keys() != right.attrs.keys():
                return False
            pending.extend((left.attrs[k], right.attrs[k]) for k in left.attrs)
        elif isinstance(left, dict):
            if list(left) != list(right):
                return False
            pending.extend((left[k], right[k]) for k in left)
        elif isinstance(left, list):
            if len(left) != len(right):
                return False
            pending.extend(zip(left, right))
        elif left != right:
            return False
    return True


def command(code, values):
    return RubyObject("RPG::EventCommand", {"@code": code, "@indent": 0, "@parameters": values})


def numbered_page(obj, event_id, name):
    events = obj.attrs.get("@events")
    check(type(events) is dict, "Hoenn map lacks its event inventory")
    event = events.get(event_id)
    check(type(event) is RubyObject and event.name == "RPG::Event" and event.attrs.get("@name") == name
          and type(event.attrs.get("@id")) is int and event.attrs["@id"] == event_id,
          "not the exact reviewed Hoenn door")
    pages = event.attrs.get("@pages")
    check(type(pages) is list and len(pages) == 1 and type(pages[0]) is RubyObject and
          pages[0].name == "RPG::Event::Page", "reviewed Hoenn door page shape changed")
    ops = pages[0].attrs.get("@list")
    check(type(ops) is list, "reviewed Hoenn door commands missing")
    return ops


def tone(command_row, shade):
    if type(command_row) is not RubyObject:
        return False
    args = command_row.attrs.get("@parameters")
    if type(args) is not list or len(args) != 2 or type(args[0]) is not RubyData or args[0].name != "Tone":
        return False
    shape = {16: "<4f", 32: "<4d"}.get(len(args[0].data))
    return bool(shape and struct.unpack(shape, args[0].data) == (shade,shade,shade,0) and
                equal(command_row, command(223, [args[0], 6])))


def verify_hoenn_map_change(path, planned, compiled):
    """Allow only exact known door effects or equivalent native Marshal bytes."""
    check(path in HOENN_SIMPLE_DOORS, "unreviewed Hoenn map")
    source, actual = load_map(planned), load_map(compiled)
    replacements = {}
    for eid, (name, dest, x, y) in HOENN_SIMPLE_DOORS[path].items():
        old, new = (numbered_page(m, eid, name) for m in (source, actual))
        check(equal(old, [command(201,[0,dest,x,y,2,0]), command(0,[])]),
              "trusted source is not the reviewed Hoenn transfer")
        if equal(old, new):
            continue
        sound = RubyObject("RPG::AudioFile", {"@name": b"Exit Door", "@volume": 80, "@pitch": 100})
        check(len(new) == 6 and equal(new[0], command(250,[sound])) and tone(new[1],-255)
              and equal(new[2], command(106,[8])) and equal(new[3], command(201,[0,dest,x,y,2,1]))
              and tone(new[4],0) and equal(new[5], command(0,[])),
              "unexpected compiler-generated Hoenn door sequence")
        check(id(new) not in replacements, "compiled Hoenn door shares command list")
        replacements[id(new)] = old
    check(equal(source, actual, replacements), "compiled Hoenn map semantics changed outside reviewed doors")
