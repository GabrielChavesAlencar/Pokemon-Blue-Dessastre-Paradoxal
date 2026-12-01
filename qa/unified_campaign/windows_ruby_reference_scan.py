"""Read official RMXP compressed script containers and lex without evaluating input."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
import zlib

from qa.unified_campaign import preflight
from qa.unified_campaign.johto_mapping import RemapBlocked
from server.ruby_marshal import loads

LEXER = Path(__file__).with_name("windows_ruby_lex.rb")
MAX_SECTION = 2_000_000
MAX_INPUT = 30_000_000


def inflate(raw,where):
    if not isinstance(raw,bytes):
        raise RemapBlocked("unexpected_script_payload",where)
    decoder=zlib.decompressobj()
    try:
        result=decoder.decompress(raw,MAX_SECTION+1)
    except zlib.error as error:
        raise RemapBlocked("script_section_not_compatible_zlib",where) from error
    if len(result)>MAX_SECTION or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise RemapBlocked("oversized_or_unexpected_script_stream",where)
    return result.decode("utf-8",errors="replace")


def members(obj, *, plugins):
    if not isinstance(obj,list) or not obj or len(obj)>2000:
        raise RemapBlocked("unexpected_script_table","Scripts")
    for i,row in enumerate(obj):
        where=f"section{i}"
        if not isinstance(row,list) or len(row)!=3:
            raise RemapBlocked("unexpected_script_row",where)
        if not plugins:
            if type(row[0]) is not int or not isinstance(row[1],bytes):
                raise RemapBlocked("invalid_script_section",where)
            yield where,row[2]
        else:
            if not isinstance(row[0],bytes) or not isinstance(row[1],dict) or not isinstance(row[2],list):
                raise RemapBlocked("invalid_plugin_section",where)
            for j,unit in enumerate(row[2]):
                sub=f"{where}/source{j}"
                if not isinstance(unit,list) or len(unit)!=2 or not isinstance(unit[0],bytes):
                    raise RemapBlocked("invalid_plugin_source",sub)
                yield sub,unit[1]


def lex(sources,ruby=None):
    ruby=ruby or shutil.which("ruby")
    if not ruby:
        raise RemapBlocked("ruby_lexer_unavailable","target")
    result=subprocess.run([ruby,str(LEXER)],input=json.dumps(sources,ensure_ascii=False).encode("utf-8"),
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=70,check=True)
    data=json.loads(result.stdout)
    if not isinstance(data,list) or len(data)!=len(sources):
        raise RemapBlocked("incomplete_ruby_lexer_output","target")
    return data


def collect(game, *, lexer=lex):
    game=preflight.checked_path(game,kind="directory")
    global_limit,total,locations,sources,inputs=MAX_INPUT,0,[],[],{}
    for file in ("Scripts.rxdata","PluginScripts.rxdata"):
        key="Data/"+file
        path=preflight.checked_path(game/key,kind="file",maximum=preflight.MAX_MAP)
        raw=path.read_bytes()
        rows=loads(raw)
        count=0
        for where,compressed in members(rows,plugins=file=="PluginScripts.rxdata"):
            source=inflate(compressed,where)
            total+=len(source.encode("utf-8"))
            if total>global_limit or len(sources)>=2500:
                raise RemapBlocked("script_corpus_too_large","target")
            locations.append(key+"/"+where)
            sources.append(source)
            count+=1
        inputs[key]={"archive_sha256":hashlib.sha256(raw).hexdigest(),"lexed_members":count}
    targets,opaque,samples={},Counter(),{}
    for where,result in zip(locations,lexer(sources),strict=True):
        for line,kind,mid in result["literal_candidates"]:
            row=targets.setdefault(mid,{"hits":0,"examples":[]})
            row["hits"]+=1
            if len(row["examples"])<4:
                row["examples"].append(f"{where}:{line}:{kind}")
        for line,kind in result["opacity"]:
            opaque[kind]+=1
            pos=samples.setdefault(kind,[])
            if len(pos)<4:
                pos.append(f"{where}:{line}")
    return {"status":"PARTIAL_RUBY_LEXICAL_REFERENCES", "review_complete":False,
            "sources":inputs,"possible_literal_targets":targets,"recognized_dynamic":dict(opaque),
            "dynamic_sample_positions":samples, "evaluation":False,"writes":0,
            "safe_to_merge":False,"can_install":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game",type=Path,required=True)
    p.add_argument("--ruby",help="executável Ruby confiável local (Ripper; sem executar o jogo)")
    args=p.parse_args()
    try:
        print(json.dumps(collect(args.game,lexer=lambda src:lex(src,args.ruby)),indent=2))
    except (ValueError,OSError,TypeError,subprocess.SubprocessError):
        p.exit(2,"Não foi possível concluir a triagem léxica; nenhuma referência foi liberada.\n")
    return 2


if __name__=="__main__":
    raise SystemExit(main())
