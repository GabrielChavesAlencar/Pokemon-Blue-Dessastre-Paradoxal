"""Keep the validated SOS triples when compiling the owned Android workshop."""
import re
from hashlib import sha1

from qa.mapid_lab.android_integrated_compile_boundary import REQUEST
from qa.mapid_lab.android_integrated_sos_compile import fields, sos_rows, valid

PATCH_PATH="Plugins/[DBK_000] Deluxe Battle Kit/[000] Essentials Patches/[000] Compiler.rb"
UPSTREAM_BLOB="55c72bf8d5b2fa3337bb3dfc952b56fa31ab9b8e"
NAME=b"[DBK] SOS Battles"
SEAM=re.compile(rb'(?m)^(                )FileLineData\.setSection\(section_name, key, contents\[key\]\)(\r?)$')
GUARD=b'next if key == "ConditionalSOS" && plugin == "'+NAME+b'" && File.file?("'+REQUEST.encode("ascii")+b'")'


def scoped_compiler_guard(raw):
    """Alter just the first optional PBS merge for that one schema field."""
    if type(raw) is not bytes or GUARD in raw or raw.count(b"def modify_pbs_file_contents_before_compiling")!=1:
        raise ValueError("unexpected Deluxe Battle Kit compiler")
    begin=raw.index(b"def modify_pbs_file_contents_before_compiling")
    after=raw.index(b"def self.register",begin)
    projected,count=SEAM.subn(lambda m:m[1]+GUARD+m[2]+b"\n"+m[0],raw[begin:after])
    if count!=1:
        raise ValueError("optional SOS PBS merge seam is not unique")
    return raw[:begin]+projected+raw[after:]


def source_is_pinned(raw):
    return type(raw) is bytes and sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest()==UPSTREAM_BLOB


def validate_same_conditional_rewrite(original, changed, reference):
    """Return the exact preimage only if the merge dropped empty SOS fields.

    Compare the entire file outside ConditionalSOS. Never infer values, touch
    a different field, or treat arbitrary changed bytes as owned source.
    """
    if not all(type(value) is bytes for value in (original,changed,reference)):
        raise ValueError("invalid SOS recovery inputs")
    def extract(raw):
        lines=raw.splitlines(keepends=True)
        mapping={}
        positions=set()
        for section,idx,m in sos_rows(raw):
            if section in mapping:
                raise ValueError("ambiguous SOS section")
            mapping[section]=fields(m[2])
            positions.add(idx)
        return mapping,b"".join(line for i,line in enumerate(lines) if i not in positions)
    before,remaining=extract(original)
    after,rest=extract(changed)
    ref,_=extract(reference)
    if rest!=remaining or before.keys()!=after.keys() or not before or original==changed:
        raise ValueError("source changed beyond the exact SOS rewrite")
    altered=0
    for key in before:
        good,bad=before[key],after[key]
        if not valid(good):
            raise ValueError("private SOS preimage was not valid")
        if good==bad:
            continue
        tokens=[x for x in good if x]
        if key not in ref or good!=ref[key] or len(tokens)==len(good) or bad!=tokens:
            raise ValueError("unowned ConditionalSOS rewrite")
        altered+=1
    if not altered:
        raise ValueError("nothing to restore")
    return original,altered
