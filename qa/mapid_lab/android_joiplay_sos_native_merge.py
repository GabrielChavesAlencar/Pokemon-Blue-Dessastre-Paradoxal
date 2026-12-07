"""Preserve the observed DBK merge while repairing the misplaced SOS CSV fields."""
from qa.mapid_lab.android_integrated_compile_receipt import record,require
from qa.mapid_lab.android_integrated_sos_compile import fields,sos_rows,valid

# Read-only audit of this exact, already-owned 991-map compile attempt.
OBSERVED={
 "PBS/moves.txt": (
  "5e10c802a09f487b09167cf25dcfa01c18bbd3acf496a75c5bb4eb06559a0f9f",
  "a6e36357fa417d216f61b560c2fa5afdd2f868ec660e7fc8016fb9e1cf99b3e5"),
 "PBS/moves_Gen_9_Pack.txt": (
  "606932796e1cc9c5bebc123f7bf9597dfe10145d3a69b9288aef41bbf39e9cb9",
  "1c2bed0b81f42fa44083c1961f334092ff4f2c8061a032d8ba2681c7ee173689"),
 "PBS/pokemon.txt": (
  "9c8ae40dea7071af061c3fab0731c6a57d71af178b7dc9381f9626819b3fc190",
  "916bf3555cadd4c3b49edb5c1d7d22008c5b7db843b3cb0a4fbbaed4b77e5187"),
 "PBS/pokemon_base_Gen_9_Pack.txt": (
  "fc620653eaf006cac911866ab1f0d8fd2bf788597d0705a2439f4484d62fa0ed",
  "74f1eacfd2b5c96b9219ada134e3fceb7baab49c3489d25abe15aa636f610e7d"),
 "PBS/pokemon_forms.txt": (
  "4539aab004d846afaaec5241ea83e0632c10b49f0919650be5b6bc891ff33f2f",
  "47e3c71ae5de1c41cbc25b0edf7042d7b442ac9e78dac8f629caf2ae5233394a"),
 "PBS/pokemon_forms_Gen_9_Pack.txt": (
  "237c38a242e4420e3d03edf75d7fdf501a3d51bb835a9e35e7058e78eb2a8877",
  "264e034130c6a64287a3ad6fe822119b253f3335d65cdc70305518870d121e9b"),
}


def repair_fields(raw, reference):
    """Use the exact source row, never invent blanks or drop other PBS data."""
    refs={}
    for key,_,m in sos_rows(reference):
        require(key not in refs and valid(fields(m[2])),"invalid or duplicate owned SOS reference")
        refs[key]=m[2]
    lines=raw.splitlines(keepends=True)
    fixes=0
    seen=set()
    for key,i,m in sos_rows(raw):
        require(key not in seen,"duplicate compiled SOS key")
        seen.add(key)
        before=fields(m[2])
        own=refs.get(key)
        expected=fields(own) if own is not None else None
        if expected is not None and expected!=before and [v for v in expected if v]==before:
            lines[i]=m[1]+own+m[3]
            fixes+=1
        else:
            require(valid(before),"SOS values do not match the owned field reference")
    fixed=b"".join(lines)
    require(all(valid(fields(m[2])) for _,_,m in sos_rows(fixed)),"SOS repair left invalid triples")
    return fixed,fixes


def plan_merged(source, transport, assets, *, pairs=OBSERVED):
    require(assets.keys()==pairs.keys()==OBSERVED.keys(),"incomplete native six-file audit")
    updates={}
    repaired=0
    for path,(original,observed,reference) in sorted(assets.items()):
        require(path not in source["files"],"source scope pins the file; use a new owned recipe")
        old,new=record(original),record(observed)
        require(old==transport.get(path) and (old["sha256"],new["sha256"])==pairs[path],
                "PBS file is outside the observed native merge: "+path)
        if path.startswith("PBS/pokemon"):
            refpath="PBS/Plugins/[DBK] SOS Battles/"+path.rsplit("/",1)[1]
            require(type(reference) is bytes and record(reference)==transport.get(refpath),"unattested SOS reference")
            fixed,n=repair_fields(observed,reference)
            repaired+=n
        else:
            require(reference is None,"unexpected move data reference")
            fixed=observed
        updates[path]=fixed
    require(repaired>0,"native SOS audit had no exact property correction")
    return updates,repaired
