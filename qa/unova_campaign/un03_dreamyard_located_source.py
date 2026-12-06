"""Find BW1 Dreamyard's specifically catalogued Plasma encounters; records only, no game data writes."""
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


class Tokens(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tokens=[]
        self.ignore=0

    def handle_starttag(self, tag, attrs):
        values=dict(attrs)
        if tag in ("script","style"):
            self.ignore+=1
        if not self.ignore and tag in ("img","a"):
            # Species are often image-only; filenames are not a name source.
            self.add(values.get("alt","") or values.get("title",""))
        if tag in ("table","tr","h2","h3","h4","h5"):
            self.add("<"+tag+">")

    def handle_endtag(self, tag):
        if tag in ("script","style"):
            self.ignore=max(0,self.ignore-1)
        if tag in ("table","tr","h2","h3","h4","h5"):
            self.add("</"+tag+">")

    def add(self, s):
        if not self.ignore:
            clean=" ".join(html.unescape(s).split())
            if clean:
                self.tokens.append(clean)

    def handle_data(self,s):
        self.add(s)


def read_candidates(source):
    parser=Tokens()
    parser.feed(source)
    tokens=parser.tokens
    version=""
    receipt=[]
    for i,t in enumerate(tokens):
        if re.fullmatch(r"Pok[eé]mon Black & White|Black & White|Pok[eé]mon Black and White|Black and White",t,re.I):
            version="BW1"
        elif BW2.search(t) and len(t)<100:
            version="B2W2"
        if not PLASMA.search(t) or len(t)>70:
            continue
        # Record factual nearby matches only. Do not infer that the next
        # Pokémon belongs to this grunt or that page order is scripted order.
        around=" ".join(tokens[max(i-18,0):i+52])
        species=sorted({m.group().capitalize() for m in SPECIES.finditer(around)})
        levels=sorted({int(n) for n in LEVEL.findall(around)})
        # Adjacent species/level tokens without other intervening trainer labels.
        tail=" ".join(tokens[i+1:i+30]).split("Grunt",1)[0]
        guesses=[]
        for sp in SPECIES.finditer(tail):
            after=tail[sp.end():sp.end()+48]
            match=LEVEL.search(after)
            if match and not SPECIES.search(after[:match.start()]):
                guesses.append([sp.group().capitalize(),int(match.group(1))])
        if species:
            receipt.append({"token":i,"version_heading":version or "UNKNOWN",
                            "species_near_label":species,"levels_near_label":levels,
                            "adjacent_species_level_candidates":guesses[:6],
                            "bw1_mentioned_near_label":bool(BW1.search(around))})
    return {"is_dreamyard_page":any("dreamyard" in t.lower() for t in tokens[:200]),
            "bw1_present":any(BW1.search(t) for t in tokens),
            "plasma_row_candidates":receipt[:24]}


def main():
    require(os.getenv("GITHUB_ACTIONS")=="true" and
            os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified",
            "hosted Unova branch only")
    # Synthetic parser control, not a claim about the teams or the game.
    control=read_candidates("<h1>Dreamyard</h1><h3>Pokémon Black and White</h3><p>Team Plasma Grunt</p><img alt='Patrat'><p>Lv. 19</p>")
    require(control["plasma_row_candidates"][0]["adjacent_species_level_candidates"]==[["Patrat",19]],"parser control failed")
    report={}
    for key,url in SOURCES.items():
        try:
            raw=subprocess.check_output(["curl","-fLsS","--proto","=https","--proto-redir","=https",
                                         "--max-time","30","--max-filesize",str(CAP),url],
                                        stderr=subprocess.PIPE,timeout=37)
            require(1000<=len(raw)<=CAP,"web source size out of scope")
            report[key]={"source":url,**read_candidates(raw.decode("utf-8",errors="replace"))}
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired) as e:
            report[key]={"source":url,"fetch_error":type(e).__name__,"curl_exit":getattr(e,"returncode",None)}
    require(any(r.get("is_dreamyard_page") for r in report.values()),"no verified Dreamyard page returned")
    print("UNOVA_UN03_DREAMYARD_LOCATED_SOURCE_CANDIDATES_ONLY",json.dumps({
        "sources":report,"party_rows_final":False,"battle_order_verified":False,
        "raw_pages_saved":False,"published":False},sort_keys=True))


if __name__=="__main__":
    main()
