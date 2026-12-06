"""Associate Dreamyard BW1 trainers with species inside the same HTML table/row."""
import html
from html.parser import HTMLParser
import json
import os
import re
import subprocess

from source_inventory import require

SOURCES={
    "serebii":"https://www.serebii.net/pokearth/unova/dreamyard.shtml",
    "bulbapedia":"https://bulbapedia.bulbagarden.net/wiki/Dreamyard",
}
CAP=2_500_000
BW1=re.compile(r"Pok[eé]mon\s+Black\s+(?:and|&)\s+White(?!\s*2)|Black\s*(?:/|&|and)\s*White(?!\s*2)", re.I)
BW2=re.compile(r"Black\s*2\s*(?:/|&|and)\s*(?:Pok[eé]mon\s+)?White\s*2", re.I)
PLASMA=re.compile(r"\b(?:Team\s*)?Plasma\s*Grunt\b",re.I)
MOVELESS={"Patrat","Purrloin","Munna"}
SPECIES=re.compile(r"\b(?:"+"|".join(sorted(MOVELESS))+r")\b", re.I)
LEVEL=re.compile(r"(?:Lv\s*\.?|Level)\s*:?\s*(\d{1,2})\b",re.I)


MOVES={"tackle","bite","leer","bide","detect","sand attack","sand-attack","scratch",
       "growl","assist","pursuit","quick attack","hypnosis","work up","odorsleuth","odor sleuth",
       "fury swipes","astonish","fake out"}
STRUCTURES={"table","tr","td"}


class Rows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.version=""
        self.stack=[]
        self.node_count=0
        self.content={}
        self.labels=[]
        self.ignore=0

    def add(self,s):
        if self.ignore:
            return
        s=" ".join(html.unescape(s).split())
        if not s:
            return
        if re.fullmatch(r"Pok[eé]mon Black & White|Black & White|Pok[eé]mon Black and White|Black and White",s,re.I):
            self.version="BW1"
        elif BW2.search(s) and len(s)<100:
            self.version="B2W2"
        record=self.classify(s)
        if record:
            for key in self.stack:
                self.content[key].append(record)
        if record and record[0]=="trainer" and self.version=="BW1":
            self.labels.append(self.stack[:])

    def classify(self,s):
        if len(s)>95:
            return None
        if PLASMA.search(s):
            return ("trainer","plasma")
        if SPECIES.fullmatch(s):
            return ("species",s.capitalize())
        level=LEVEL.fullmatch(s)
        if level:
            return ("level",int(level.group(1)))
        if s.lower() in MOVES:
            return ("move",s.lower())
        if s in ("Male","Female"):
            return ("gender",s)
        return None

    def handle_starttag(self, tag, attrs):
        if tag in ("script","style"):
            self.ignore+=1
        if self.ignore:
            return
        if tag in STRUCTURES:
            self.node_count+=1
            key=(tag,self.node_count)
            self.stack.append(key)
            self.content[key]=[]
        attrs=dict(attrs)
        if tag=="img":
            self.add(attrs.get("alt","") or attrs.get("title",""))

    def handle_endtag(self,tag):
        if tag in ("script","style"):
            self.ignore=max(0,self.ignore-1)
        if self.ignore or tag not in STRUCTURES:
            return
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                self.stack=self.stack[:i]
                break

    def handle_data(self,s):
        self.add(s)


def records(page):
    p=Rows()
    p.feed(page)
    selected=[]
    for chain in p.labels:
        rows=[]
        for key in reversed(chain):
            tokens=p.content.get(key,[])
            nums={x[1] for x in tokens if x[0]=="level"}
            species={x[1] for x in tokens if x[0]=="species"}
            if len(tokens)>40 or tokens.count(("trainer","plasma"))!=1 or not nums or not species:
                continue
            rows.append({"scope":key[0],"node":key[1],"species":sorted(species),
                         "levels":sorted(nums),"tokens":tokens})
        selected.append(rows[:3])
    return selected


if __name__=="__main__":
    require(os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified",
            "hosted Unova branch only")
    example='<h3>Pokémon Black and White</h3><table><tr><td>Team Plasma Grunt</td><td>Patrat</td><td>Lv. 19</td></tr><tr><td>Team Plasma Grunt</td><td>Purrloin</td><td>Lv. 12</td></tr></table>'
    control=records(example)
    require(len(control)==2 and control[0][0]["species"]==["Patrat"] and
            control[1][0]["species"]==["Purrloin"],"cannot separate trainers in one table")
    url=SOURCES["serebii"]
    raw=subprocess.check_output(["curl","-fLsS","--proto","=https","--proto-redir","=https",
                                  "--max-time","30","--max-filesize",str(CAP),url],timeout=37)
    source=raw.decode("utf-8",errors="replace")
    require(1000<len(raw)<=CAP and "Dreamyard" in source,"wrong source page")
    print("UNOVA_UN03_DREAMYARD_BW1_STRUCTURED_ROWS_SOURCE_ONLY",json.dumps({
        "source":url,"section":"BW1","trainer_containers":records(source),
        "scripted_order_verified":False,"raw_page_saved":False,"published":False},sort_keys=True))
