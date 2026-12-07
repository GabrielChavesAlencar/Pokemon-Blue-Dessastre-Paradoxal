"""Exact ConditionalSOS compiler-source preflight for the Android build copy."""
from hashlib import sha256
from pathlib import Path
import re

from qa.mapid_lab.android_integrated_compile_boundary import REQUEST

KEY=re.compile(rb"^([ \t]*ConditionalSOS[ \t]*=[ \t]*)([^#\r\n]*?)([ \t]*(?:#[^\r\n]*)?\r?\n?)$")
SECTION=re.compile(rb"^[ \t]*\[([^\]]+)\]")
EXPORT_PATH="Plugins/[DBK_009] Animated Pokemon System/[001] Compiler.rb"
SOS="PBS/Plugins/[DBK] SOS Battles"


def need(value,reason):
    if not value:
        raise ValueError(reason)


def owned_read(game,path):
    need(path.resolve(strict=True)==path and path.is_relative_to(game) and path.is_file()
         and not path.is_symlink() and path.stat().st_nlink==1,
         "Android compile source is not a regular owned file: "+path.name)
    return path.read_bytes()


def sos_rows(raw):
    section=None
    for i,line in enumerate(raw.splitlines(keepends=True)):
        name=SECTION.match(line)
        if name:
            section=name[1].strip()
        m=KEY.fullmatch(line)
        if section and m:
            yield section,i,m


def fields(value):
    return [x.strip() for x in value.split(b",")]


def valid(values):
    return len(values)%3 in (0,2) and bool(values[0]) and all(values[::3]) and all(not v or v.isdigit() for v in values[2::3])


def fixed_sos(raw,reference):
    seen={}
    needs_repair=[]
    for section,i,m in sos_rows(raw):
        v=fields(m[2])
        if not valid(v):
            needs_repair.append((section,i,m,v))
    if not needs_repair:
        return raw,0
    need(reference is not None,"ConditionalSOS has no exact matching plugin PBS")
    for section,_,m in sos_rows(reference):
        need(section not in seen,"ConditionalSOS reference duplicates an exact section")
        seen[section]=m[2]
    out=raw.splitlines(keepends=True)
    for section,i,m,values in needs_repair:
        expected=seen.get(section)
        need(expected is not None and valid(fields(expected)) and
             [x for x in values if x]==[x for x in fields(expected) if x],
             "invalid ConditionalSOS differs from its exact source section")
        out[i]=m[1]+expected+m[3]
    result=b"".join(out)
    need(all(valid(fields(m[2])) for _,_,m in sos_rows(result)),"ConditionalSOS still invalid")
    return result,len(needs_repair)


def guard_export(raw):
    changed=raw
    guard=b" && !File.file?("+repr(REQUEST).encode("ascii")+b")"
    # Only the optional export is blocked while compiling. All validation stays.
    for name in (b"write_pokemon",b"write_pokemon_forms"):
        p=rb"(?m)^([ \t]*"+name+rb" if changes_made)(\r?)$"
        changed,count=re.subn(p,lambda m:m[1]+guard+m[2],changed)
        need(count==1,"DBK export does not match its exact compile hook")
    return changed


def apply_compile_inputs(game):
    """Check all inputs before writing into the known fresh recipe copy."""
    game=Path(game).resolve(strict=True)
    need(game.name=="kanto-mapid-reindexed-182" and game.parent.name==".blue-work" and
         (game/"Data/blue-compile-request.txt").is_file(),
         "SOS protection is only for the disposable Android compile stage")
    pbs=game/"PBS"
    pending={}
    species=set()
    repairs=0
    for path in sorted(pbs.glob("pokemon*.txt")):
        if path.name.startswith("pokemon_metrics"):
            continue
        raw=owned_read(game,path)
        ref=game/SOS/path.name
        fixed,count=fixed_sos(raw,owned_read(game,ref) if ref.exists() else None)
        repairs+=count
        species.update(m[1].strip() for line in fixed.splitlines() if (m:=SECTION.match(line)))
        if fixed!=raw:
            pending[path]=fixed
    need(b"SLOWKING" in species and b"SLOWPOKE" in species,"core PBS species sections are incomplete")
    plug=game/EXPORT_PATH
    pending[plug]=guard_export(owned_read(game,plug))
    for path,data in pending.items():
        path.write_bytes(data)
    tag=sha256(pending[plug]).hexdigest()
    print(f"MAPID_ANDROID_SOS_PREFLIGHT_OK repairs={repairs} slowking=true exports=2 plugin_sha256={tag}",
          flush=True)
