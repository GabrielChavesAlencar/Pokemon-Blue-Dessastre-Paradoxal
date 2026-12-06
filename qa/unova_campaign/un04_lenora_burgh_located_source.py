"""Collect location/edition-bound Lenora and Burgh source metadata without installing teams."""
import json
import os
import re
import subprocess

from source_inventory import require
from un03_dreamyard_plasma_rows_source import LEVEL, Rows

CITIES={
    "nacrene":("https://www.serebii.net/pokearth/unova/nacrenecity.shtml","Lenora",
               {"HERDIER":18,"WATCHOG":20}),
    "castelia":("https://www.serebii.net/pokearth/unova/casteliacity.shtml","Burgh",
                {"WHIRLIPEDE":21,"DWEBBLE":21,"LEAVANNY":23}),
}
MOVES={"tackle","leer","bite","take down","retaliate","work up","crunch","hypnosis",
       "rain dance","razor leaf","string shot","pursuit","protect","poison sting","screech",
       "rock polish","smack down","bug bite","sand-attack","struggle bug","razor leaf",
       "cut","grass knot","faint attack","poison tail","synthesis","confuse ray"}


class AreaRows(Rows):
    def __init__(self, leader, candidate):
        super().__init__()
        self.leader=re.compile(r"\b"+re.escape(leader)+r"\b",re.I)
        self.label_states=[]
        self.candidate=candidate
    def classify(self,s):
        if len(s)>80:
            return None
        if self.leader.search(s) and len(s)<=36:
            self.label_states.append(self.version or "UNKNOWN")
            return ("trainer","plasma") # base reader uses this internal key for edition-labelled trainer rows
        if s.upper() in self.candidate:
            return ("species",s.upper())
        m=LEVEL.fullmatch(s)
        if m:
            return ("level",int(m.group(1)))
        if s.lower() in MOVES:
            return ("move",s.lower())
        return None


def report(source,leader,candidate):
    parser=AreaRows(leader,candidate)
    parser.feed(source)
    matches=[]
    near_rows=[]
    for chain in parser.labels:
        for key in reversed(chain):
            tokens=parser.content[key]
            if len(tokens)>105:
                continue
            species={v for k,v in tokens if k=="species"}
            if species and len(near_rows)<16:
                near_rows.append({"node": key[1], "scope":key[0],
                                  "labels":tokens.count(("trainer","plasma")), "roles":tokens[:45]})
            if tokens.count(("trainer","plasma"))!=1 or species!=set(candidate):
                continue
            parties={}
            active=None
            for kind,value in tokens:
                if kind=="species":
                    active=value
                    parties.setdefault(active,{"levels":set(),"moves":[]})
                elif kind=="level" and active:
                    parties[active]["levels"].add(value)
                elif kind=="move" and active and value not in parties[active]["moves"]:
                    parties[active]["moves"].append(value)
            if {sp:row["levels"] for sp,row in parties.items()}=={sp:{n} for sp,n in candidate.items()}:
                moves={sp:row["moves"] for sp,row in parties.items()}
                layout="interleaved"
            else:
                # Serebii gym tables put images, levels and moves on separate
                # table rows. Read species-wise columns, not the previous token.
                names=[v for k,v in tokens if k=="species"]
                levels=[v for k,v in tokens if k=="level"]
                slots=[v for k,v in tokens if k=="move"]
                compact=[k for k,_ in tokens if k!="trainer"]
                n=len(candidate)
                if (len(names)!=n or dict(zip(names,levels))!=candidate or len(levels)!=n
                    or len(slots)!=n*4 or compact!=(["species"]*n+["level"]*n+["move"]*(n*4))):
                    continue
                moves={sp:slots[4*i:4*i+4] for i,sp in enumerate(names)}
                layout="parallel_columns"
            matches.append({"table_node":key[1],"scope":key[0],"layout":layout,"party":
                {sp:{"level":candidate[sp],"known_move_labels":ms} for sp,ms in moves.items()}})
            break
    return {"matching_bw1_containers":matches[:5],
            "label_editions":parser.label_states[:20],"candidate_rows":near_rows}


if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified","hosted Unova QA only")
    demo='<h3>Pokémon Black and White</h3><table><tr><td>Gym Leader Test</td><td>Patrat</td><td>Lv. 19</td></tr></table>'
    require(report(demo,"Test",{"PATRAT":19})["matching_bw1_containers"] and not report(demo,"Test",{"PATRAT":20})["matching_bw1_containers"],"edition and party controls failed")
    result={}
    for city,(url,leader,candidate) in CITIES.items():
        try:
            body=subprocess.check_output(["curl","-fLsS","--proto","=https","--proto-redir","=https",
                                           "--max-time","35","--max-filesize","3000000",url],
                                          stderr=subprocess.PIPE,timeout=42).decode("utf-8",errors="replace")
            require(city.lower() in body.lower(),"wrong city page")
            result[city]={"source":url,"leader":leader,**report(body,leader,candidate)}
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired) as e:
            result[city]={"source":url,"fetch_error":type(e).__name__}
    matched=sum(1 for info in result.values() if info.get("matching_bw1_containers"))
    print("UNOVA_UN04_LENORA_BURGH_BW1_LOCATED_SOURCE_ONLY",json.dumps({
        "sources": result,"matched_leaders":matched,"raw_game_or_web_files_emitted":0,"can_install":False,
        "engine_tested":False,"new_map_ids":0},sort_keys=True))
