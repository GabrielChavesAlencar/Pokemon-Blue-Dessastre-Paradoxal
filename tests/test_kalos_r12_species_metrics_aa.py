import unittest

from qa.kalos_r12_corridor import species_metrics_aa as m


def count(n):
    if n == 0:
        return b"\0"
    if 0 < n < 123:
        return bytes([n + 5])
    size = (n.bit_length() + 7) // 8
    return bytes([size]) + n.to_bytes(size, "little")


def symbol(name):
    return b":" + count(len(name)) + name


def string(data):
    return b'"' + count(len(data)) + data


def num(n):
    return b"i" + count(n)


def array(*items):
    return b"[" + count(len(items)) + b"".join(items)


def document(*records):
    raw = b"\x04\x08{" + count(len(records))
    for name, fields in records:
        raw += symbol(name) + b"o" + symbol(b"GameData::SpeciesMetrics") + count(len(fields))
        raw += b"".join(symbol(key) + data for key, data in fields)
    return raw


class MetricsWitness(unittest.TestCase):
    def test_only_hue_with_real_fixnum_boundaries(self):
        a = document((b"A", [(m.HUE, num(90))]), (b"B", [(m.HUE, num(225))]))
        b = document((b"A", [(m.HUE, num(270))]), (b"B", [(m.HUE, num(135))]))
        report = m.compare(a, b)
        self.assertTrue(report["hue_only"])
        self.assertEqual(report["changed_fields"], {"@randomized_hue": 2})
        self.assertEqual((report["size_delta"], report["hue_fixnum_width_delta"]), (2, 2))

    def test_preserves_types_and_array_order(self):
        name = b"@sprite"
        a = document((b"A", [(name, array(symbol(b"X"), b"T", num(2)))]))
        b = document((b"A", [(name, array(string(b"X"), num(1), num(2)))]))
        report = m.compare(a, b)
        self.assertEqual(report["changed_fields"], {"@sprite": 1})
        sample = report["samples"][0]
        self.assertEqual(sample["a1"]["value"][0]["type"], "symbol")
        self.assertEqual(sample["a2"]["value"][0]["type"], "string")
        self.assertEqual(sample["a1"]["value"][1]["type"], "boolean")
        self.assertEqual(sample["a2"]["value"][1]["type"], "integer")
        c = document((b"A", [(name, array(num(2), b"T", symbol(b"X")))]))
        self.assertEqual(m.compare(a, c)["changed_fields"], {"@sprite": 1})

    def test_hash_and_field_order_and_missing_keys(self):
        a = document((b"A", [(b"@x", num(3)), (b"@y", num(4))]), (b"B", []), (b"C", []))
        b = document((b"B", []), (b"A", [(b"@y", num(4)), (b"@x", num(3))]), (b"D", []))
        report = m.compare(a, b)
        self.assertTrue(report["key_order_changed"])
        self.assertEqual(report["field_order_changed_records"], 1)
        self.assertEqual(report["removed_sample"], ["C"])
        self.assertEqual(report["added_sample"], ["D"])

    def test_encoding_and_object_reference_preserved(self):
        encoded = b"I" + string(b"PBS") + count(1) + symbol(b"E") + b"T"
        first = document((b"A", [(b"@one", encoded), (b"@two", b"@" + count(2))]))
        second = document((b"A", [(b"@one", encoded), (b"@two", encoded)]))
        self.assertEqual(m.compare(first, second)["changed_fields"], {})
        plain = document((b"A", [(b"@one", encoded), (b"@two", string(b"PBS"))]))
        self.assertEqual(m.compare(first, plain)["changed_fields"], {"@two": 1})

    def test_samples_bounded_and_trailing_data_refused(self):
        a = document(*((f"S{i}".encode(), []) for i in range(12)))
        b = document()
        self.assertEqual(m.compare(a, b)["removed"], 12)
        self.assertEqual(len(m.compare(a, b)["removed_sample"]), m.SAMPLE_LIMIT)
        with self.assertRaisesRegex(ValueError, "root"):
            m.decode(a + b"0")

    def test_capture_must_match_both_later_inventory_rows(self):
        a = document((b"A", [(m.HUE, num(90))]))
        b = document((b"A", [(m.HUE, num(135))]))
        snapshots = {(arm, stage): {"files": {m.RELATIVE: m.row(blob)}}
                     for arm, blob in (("A1", a), ("A2", b)) for stage in ("scripts_restored", "sealed")}
        self.assertTrue(m.compare_captured({"A1": a, "A2": b}, snapshots)["hue_only"])
        snapshots["A2", "sealed"]["files"][m.RELATIVE] = m.row(a)
        with self.assertRaisesRegex(ValueError, "A2 metrics capture differs at sealed"):
            m.compare_captured({"A1": a, "A2": b}, snapshots)


if __name__ == "__main__":
    unittest.main()
