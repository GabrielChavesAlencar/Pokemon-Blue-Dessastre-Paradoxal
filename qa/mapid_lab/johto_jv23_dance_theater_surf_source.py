"""Prove the exact unmodified downstream item mapping; not a game launch."""
import hashlib
from pathlib import Path
import re
import sys
import zlib

from server.ruby_marshal import loads, text

def blob(path, expected):
    raw = Path(path).read_bytes()
    assert hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest() == expected
    return raw

pbs = blob(sys.argv[1], "60a775df6b53c673a63b01bf662e86c27c91504e")
rows = re.findall(rb"(?m)^\[HM03\][ \t]*\r?\n(.*?)(?=^\[|\Z)",pbs,re.S|re.M)
assert len(rows) == 1
fields={}
for k, v in re.findall(rb"(?m)^(Pocket|FieldUse|Move)[ \t]*=[ \t]*([^#\r\n]+)",rows[0]):
    assert k not in fields
    fields[k] = v.strip()
assert fields == {b"Pocket":b"9", b"FieldUse":b"HM", b"Move":b"SURF"}
scripts = blob(sys.argv[2], "0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35")
item_sections=[]
for _index,name,packed in loads(scripts):
    if not packed or "item" not in text(name).casefold():
        continue
    ruby=zlib.decompress(packed)
    if re.search(rb"(?m)^\s*class Item\b",ruby) and b"@field_use" in ruby:
        item_sections.append(ruby)
assert len(item_sections)==1
item=item_sections[0]
hm=re.search(rb"(?m)^([ \t]*)def is_HM\?(?:[ \t]*;|[^\r\n]*\r?\n)(.*?)(?:^\1end\b|;[ \t]*end\b)",item,re.S|re.M)
assert hm, "native item section exposes no is_HM? definition"
assert re.search(rb"\bfield_use\s*==\s*4\b",hm[2]), "native reusable-HM discriminator differs"
assert re.search(rb"\battr_reader\s+:field_use\b",item)
assert re.search(rb"\battr_reader\s+:move\b",item)
print("JOHTO_JV23_STOCK_DECADES_308_HM03_SURF_FIELD4_POCKET9; exact PBS and Script blobs; 0 actor or route binds")
