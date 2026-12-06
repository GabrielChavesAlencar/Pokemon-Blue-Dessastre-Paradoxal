"""Inert decoder for the Marshal subset used by GameData::SpeciesMetrics."""
from collections import Counter
from hashlib import sha256
import re
import stat

RELATIVE = "Data/species_metrics.dat"
MAX_BYTES = 2 * 1024 * 1024
SAMPLE_LIMIT = 6
HUE = b"@randomized_hue"
IDENTIFIER = re.compile(rb"[@A-Za-z0-9_]{1,100}\Z")


def need(condition, message):
    if not condition:
        raise ValueError(message)


class MetricsReader:
    """Read data only. Unknown tags and cyclic or forward references fail closed."""

    def __init__(self, raw):
        need(2 < len(raw) <= MAX_BYTES and raw.startswith(b"\x04\x08"), "unexpected metrics Marshal header")
        self.raw = raw
        self.offset = 2
        self.objects = []
        self.symbols = []

    def take(self, size):
        end = self.offset + size
        need(0 <= size and end <= len(self.raw), "truncated metrics Marshal")
        value = self.raw[self.offset:end]
        self.offset = end
        return value

    def integer(self):
        head = int.from_bytes(self.take(1), signed=True)
        if head == 0:
            return 0
        if head < -4:
            return head + 5
        if head > 4:
            return head - 5
        width = abs(head)
        word = int.from_bytes(self.take(width), "little")
        return word if head > 0 else word - (1 << (8 * width))

    def count(self):
        value = self.integer()
        need(0 <= value <= 50_000, "metrics collection exceeds supported bounds")
        return value

    def reference(self, table):
        index = self.count()
        need(index < len(table) and table[index] is not None, "unsupported metrics reference")
        return table[index]

    def read(self, depth=0):
        need(depth < 32, "metrics nesting exceeds supported bounds")
        tag = self.take(1)
        read = lambda: self.read(depth + 1)
        if tag == b"i":
            return ("integer", self.integer())
        if tag == b"0":
            return ("nil", None)
        if tag in (b"T", b"F"):
            return ("boolean", tag == b"T")
        if tag == b":":
            value = ("symbol", self.take(self.count()))
            self.symbols.append(value)
            return value
        if tag == b";":
            return self.reference(self.symbols)
        if tag == b"@":
            return self.reference(self.objects)
        if tag == b'I':
            index = len(self.objects)
            need(self.raw[self.offset:self.offset + 1] == b'"', "unsupported metrics instance variables")
            value = read()
            variables = tuple((read(), read()) for _ in range(self.count()))
            result = ("string", (value[1][0], variables))
            self.objects[index] = result
            return result
        need(tag in (b'"', b"[", b"{", b"o"), "unsupported metrics Marshal tag")
        index = len(self.objects)
        self.objects.append(None)
        if tag == b'"':
            value = ("string", (self.take(self.count()), ()))
        elif tag == b"[":
            value = ("array", tuple(read() for _ in range(self.count())))
        elif tag == b"{":
            value = ("hash", tuple((read(), read()) for _ in range(self.count())))
        else:
            klass = read()
            need(klass == ("symbol", b"GameData::SpeciesMetrics"), "unexpected metrics class")
            value = ("metric", tuple((read(), read()) for _ in range(self.count())))
        self.objects[index] = value
        return value


def named_rows(values, what):
    rows = {}
    for key, row in values:
        kind, name = key
        need(kind == "symbol" and IDENTIFIER.fullmatch(name) and name not in rows,
             f"unexpected or duplicate metrics {what}")
        rows[name] = row
    return rows


def decode(raw):
    reader = MetricsReader(raw)
    kind, records = reader.read()
    need(kind == "hash" and reader.offset == len(raw), "unexpected metrics root")
    rows = {}
    for key, (kind, value) in named_rows(records, "key").items():
        need(kind == "metric", "unexpected metrics record")
        fields = named_rows(value, "field")
        for node in fields.values():
            scalars = node[1] if node[0] == "array" else (node,)
            need(all(kind in ("nil", "boolean", "integer", "symbol", "string") for kind, _ in scalars),
                 "unsupported compound metric field")
            for kind, data in scalars:
                if kind == "string":
                    need(all(k[0] == "symbol" and v[0] in ("boolean", "symbol", "string")
                             and (v[0] != "string" or not v[1][1]) for k, v in data[1]),
                         "unsupported metrics string encoding")
        rows[key] = fields
    return rows


def report_value(node):
    if node is None:
        return None
    kind, value = node
    if kind == "array":
        value = [report_value(item) for item in value[:8]]
    elif kind == "symbol":
        value = value[:80].decode("ascii", errors="backslashreplace")
    elif kind == "string":
        value = {"bytes_hex": value[0][:40].hex(),
                 "attributes": [[report_value(key), report_value(item)] for key, item in value[1][:4]]}
    elif kind in ("hash", "metric"):
        value = {"entries": len(value)}
    return {"type": kind, "value": value}


def row(raw):
    return {"size": len(raw), "sha256": sha256(raw).hexdigest()}


def read_blob(path):
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and 2 < info.st_size <= MAX_BYTES, "unexpected metrics file")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    need(len(data) == info.st_size, "metrics file changed during capture")
    return data


def compare_captured(blobs, snapshots):
    for arm, raw in blobs.items():
        for stage in ("scripts_restored", "sealed"):
            need(snapshots[arm, stage]["files"].get(RELATIVE) == row(raw),
                 f"{arm} metrics capture differs at {stage}")
    return compare(blobs["A1"], blobs["A2"])


def compare(a, b):
    left, right = decode(a), decode(b)
    removed = sorted(left.keys() - right.keys())
    added = sorted(right.keys() - left.keys())
    common = left.keys() & right.keys()
    key_order_changed = [k for k in left if k in common] != [k for k in right if k in common]
    fields = Counter()
    field_order_changed = 0
    samples = []
    width_delta = 0
    hues_valid = True
    for key in sorted(common):
        before, after = left[key], right[key]
        shared = before.keys() & after.keys()
        if [f for f in before if f in shared] != [f for f in after if f in shared]:
            field_order_changed += 1
        for field in sorted(before.keys() | after.keys()):
            old, new = before.get(field), after.get(field)
            if old == new:
                continue
            field_name = field.decode("ascii")
            fields[field_name] += 1
            if len(samples) < SAMPLE_LIMIT:
                samples.append({"key": key.decode("ascii"), "field": field_name,
                                "a1": report_value(old), "a2": report_value(new)})
            if field == HUE:
                valid = all(value and value[0] == "integer" and value[1] in range(45, 316, 45)
                            for value in (old, new))
                hues_valid = hues_valid and valid
                if valid:
                    width_delta += sum(int(new[1] > cutoff) - int(old[1] > cutoff)
                                       for cutoff in (122, 255))
    hue_only = (fields.keys() == {HUE.decode("ascii")} and not removed and not added and
                not key_order_changed and field_order_changed == 0 and hues_valid)
    return {"a1": row(a), "a2": row(b), "records": [len(left), len(right)],
            "removed": len(removed), "added": len(added), "key_order_changed": key_order_changed,
            "removed_sample": [key.decode("ascii") for key in removed[:SAMPLE_LIMIT]],
            "added_sample": [key.decode("ascii") for key in added[:SAMPLE_LIMIT]],
            "field_order_changed_records": field_order_changed, "changed_fields": dict(fields),
            "samples": samples, "hue_only": hue_only, "size_delta": len(b) - len(a),
            "hue_fixnum_width_delta": width_delta if hue_only else None}
