"""QA-only inert save witness for the disposable Android M03 normal preview.

Only bounded byte snapshots are accepted here, never paths or personal saves.
The emulator harness must establish ownership, stable reads, a clean first slot
and a fresh JoiPlay process separately. This module never executes Ruby code.
"""

from dataclasses import dataclass
from hashlib import sha256
from hmac import compare_digest

from server.ruby_marshal import Reader


MAX_BYTES = 8 * 1024 * 1024
MAX_NODES = 350_000
TARGET = (10000, 5, 6)
TREE = (10000, 3, b"A")


class ReceiptError(ValueError):
    """The snapshot cannot establish the required stock save evidence."""


@dataclass(eq=False)
class _Link:
    target: object


@dataclass(eq=False)
class _Hash:
    pairs: list


@dataclass(eq=False)
class _Object:
    name: str
    fields: list


@dataclass(eq=False)
class _Wrapped:
    value: object


class _SaveReader(Reader):
    """Keep Hash pairs and audited object fields, not lossy Python mappings."""

    def __init__(self, raw):
        super().__init__(raw)
        self.visits = 0

    def read(self, depth=0):
        self.visits += 1
        if depth > 96 or self.visits > MAX_NODES:
            raise ReceiptError("save structure exceeds QA bounds")

        tag = self.data[self.i:self.i + 1]
        if tag not in (b"{", b"}", b"o", b"@", b"I", b"C", b"e", b":", b"l"):
            return super().read(depth)

        self.take(1)

        def child():
            return self.read(depth + 1)

        if tag == b":":
            symbol = self.take(self.count()).decode("utf-8", errors="surrogateescape")
            self.symbols.append(symbol)
            return symbol

        if tag == b"@":
            return _Link(self.objects[self.count()])

        if tag in (b"{", b"}"):
            result = _Hash([])
            self.objects.append(result)
            for _ in range(self.count()):
                result.pairs.append((child(), child()))
            if tag == b"}":
                child()
            return result

        if tag == b"o":
            name = child()
            if type(name) is not str:
                raise ReceiptError("non-symbol object class")
            result = _Object(name, [])
            self.objects.append(result)
            for _ in range(self.count()):
                key = child()
                if type(key) is not str:
                    raise ReceiptError("non-symbol instance variable")
                result.fields.append((key, child()))
            return result

        if tag == b"I":
            value = child()
            count = self.count()
            fields = [(child(), child()) for _ in range(count)]
            if type(value) is bytes and (
                fields == [] or (
                    count == 1 and fields[0][0] == "E" and type(fields[0][1]) is bool
                )
            ):
                return value
            return _Wrapped(value)

        if tag == b"l":
            self.i -= 1
            return _Wrapped(super().read(depth))

        child()
        return _Wrapped(child())


def _unwrap(value):
    while isinstance(value, (_Link, _Wrapped)):
        value = value.target if isinstance(value, _Link) else value.value
    return value


def _named(pairs, key):
    # Ruby symbol references are normal. Ruby string/object-link aliases are
    # not equivalent, and must never silently shadow an audited symbol key.
    def same_name(candidate):
        candidate = _unwrap(candidate)
        return (type(candidate) is str and candidate == key) or (
            type(candidate) is bytes and candidate == key.encode("ascii")
        )

    matches = [(k, v) for k, v in pairs if same_name(k)]
    if len(matches) != 1 or type(matches[0][0]) is not str:
        raise ReceiptError(f"missing, duplicate or aliased field: {key}")
    return matches[0][1]


def _fields(value, name):
    if type(value) is not _Object or value.name != name:
        raise ReceiptError(f"missing direct stock object: {name}")
    return value.fields


def _int(fields, key):
    value = _named(fields, key)
    if type(value) is not int:
        raise ReceiptError(f"non-native integer field: {key}")
    return value


def _tree_on(value):
    if type(value) is not _Hash:
        raise ReceiptError("self-switch data is not a direct Hash")

    matches = []
    for key, flag in value.pairs:
        raw = _unwrap(key)
        if type(raw) is list and len(raw) == 3:
            a, b, c = map(_unwrap, raw)
            if type(a) is int and type(b) is int and c in (b"A", "A") and (a, b) == TREE[:2]:
                matches.append((key, flag))
    if len(matches) != 1:
        raise ReceiptError("required tree self-switch missing or duplicate")
    key, flag = matches[0]
    if (
        type(key) is not list
        or tuple(type(k) for k in key) != (int, int, bytes)
        or tuple(key) != TREE
        or flag is not True
    ):
        raise ReceiptError("tree self-switch is aliased, invalid, or off")


@dataclass(frozen=True)
class SaveReceipt:
    sha256: str
    map_id: int
    x: int
    y: int
    direction: int
    save_count: int
    play_sessions: int
    tree_event_3_a: bool = True


def save_receipt(raw: bytes) -> SaveReceipt:
    """Check the exact fixture, with no object execution or unsafe lookup."""
    if type(raw) is not bytes or not 2 <= len(raw) <= MAX_BYTES:
        raise ReceiptError("invalid save snapshot size or type")
    try:
        reader = _SaveReader(raw)
        root = reader.read()
    except (ValueError, IndexError, OverflowError) as exc:
        raise ReceiptError("invalid or unsupported Marshal snapshot") from exc
    if reader.i != len(raw) or type(root) is not _Hash or raw[2:3] != b"{":
        raise ReceiptError("expected exactly one stock save Hash")

    factory = _fields(_named(root.pairs, "map_factory"), "PokemonMapFactory")
    maps = _named(factory, "@maps")
    index = _int(factory, "@mapIndex")
    if type(maps) is not list or not 0 <= index < len(maps):
        raise ReceiptError("invalid active map index")
    map_id = _int(_fields(maps[index], "Game_Map"), "@map_id")

    player = _fields(_named(root.pairs, "game_player"), "Game_Player")
    x, y, direction = (_int(player, k) for k in ("@x", "@y", "@direction"))
    if (map_id, x, y) != TARGET or direction not in (2, 4, 6, 8):
        raise ReceiptError("fixture position does not match Lab10000")

    switches = _fields(_named(root.pairs, "self_switches"), "Game_SelfSwitches")
    _tree_on(_named(switches, "@data"))
    system = _fields(_named(root.pairs, "game_system"), "Game_System")
    stats = _fields(_named(root.pairs, "stats"), "GameStats")
    save_count = _int(system, "@save_count")
    play_sessions = _int(stats, "@play_sessions")
    if save_count <= 0 or play_sessions <= 0:
        raise ReceiptError("invalid stock save counters")
    return SaveReceipt(sha256(raw).hexdigest(), map_id, x, y, direction, save_count, play_sessions)


def cold_continue_receipts(
    initial: bytes, resumed: bytes, *, observed_initial_sha256: str, observed_resumed_sha256: str
) -> tuple[SaveReceipt, SaveReceipt]:
    """Validate both normal UI save images against the independently captured SHAs."""
    before, after = save_receipt(initial), save_receipt(resumed)
    for saved, observed in ((before, observed_initial_sha256), (after, observed_resumed_sha256)):
        if (
            type(observed) is not str
            or len(observed) != 64
            or not observed.isascii()
            or not compare_digest(saved.sha256, observed)
        ):
            raise ReceiptError("captured save digest mismatch")
    if before.sha256 == after.sha256:
        raise ReceiptError("cold re-save did not produce independent bytes")
    if (
        (before.save_count, before.play_sessions) != (1, 1)
        or (after.save_count, after.play_sessions) != (2, 2)
        or before.direction != after.direction
    ):
        raise ReceiptError("normal save/Continue counters or direction changed unexpectedly")
    return before, after
