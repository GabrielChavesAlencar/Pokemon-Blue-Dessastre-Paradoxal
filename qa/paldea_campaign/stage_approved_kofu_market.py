"""Bind local wallet, apprentice and market actors without linking Cascarrafa or Porto."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image,ImageDraw
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES,event_page
from mount_approved_cabo_poco_path import ROOT
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import actor
from stage_approved_opening_art import child,require
from mount_approved_player_home import connected

FIGURES={
  "PaldeaQACascarrafaDesk":("#50716d","#d59b78","#4f3b45"),
  "trainer_PALDEA_QA_HUGO":("#758cbd","#b98062","#483e47"),
  "PaldeaQAKofuHost":("#78a8b3","#d89d6a","#624745"),
  "PaldeaQAMarketHost":("#a67869","#c99775","#603d3b"),
}
SPECS={
  8006:[("desk",(33,42),(34,42),"Kofu's forgotten wallet","PaldeaQACascarrafaDesk")],
  8007:[("guard",(29,40),(29,41),"Kofu's market apprentice","trainer_PALDEA_QA_HUGO"),
        ("kofu",(31,40),(31,41),"give Kofu his wallet","PaldeaQAKofuHost"),
        ("auction",(33,40),(33,41),"Hoenn wakame auction","PaldeaQAMarketHost")],
}

def draw(out):
    chars=out/"Graphics"/"Characters"
    trainers=out/"Graphics"/"Trainers"
    trainers.mkdir(exist_ok=True)
    for sprite,(coat,skin,hair) in FIGURES.items():
        cell=Image.new("RGBA",(28,36))
        d=ImageDraw.Draw(cell)
        d.rounded_rectangle((5,16,22,29),4,fill=coat,outline="#343341",width=2)
        d.rectangle((8,29,12,34),fill="#444557")
        d.rectangle((16,29,19,34),fill="#444557")
        d.ellipse((6,3,21,19),fill=skin,outline="#574642")
        d.pieslice((5,1,22,16),185,355,fill=hair)
        d.point((11,11),fill="#3b3135")
        d.point((16,11),fill="#3b3135")
        sheet=Image.new("RGBA",(112,144))
        for row in range(4):
            for col in range(4): sheet.paste(cell,(28*col,36*row))
        sheet.save(chars/(sprite+".png"))
        if sprite.startswith("trainer_"):
            cell.resize((112,144),Image.Resampling.NEAREST).save(trainers/"PALDEA_QA_HUGO.png")

def stage(base,out):
    base=base.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA build")
    prior=json.loads(child(base,"kofu-approaches-receipt.json").read_bytes())
    require(set(prior["maps"])=={"8006","8007"} and prior["portals"]==0 and not prior["campaign_installed"],
            "These actors require approved local routes without town links")
    shutil.copytree(base,out)
    evidence={}
    for mid,specs in SPECS.items():
        rel=f"Data/Map{mid}.rxdata"
        raw=child(base,rel).read_bytes()
        m,(w,h),cells=read_cells(raw)
        ev=m.attrs["@events"]
        require(not ev and not m.attrs["@encounter_list"],"Existing town events cannot be overwritten")
        floor={(i%w,i//w) for i,c in enumerate(cells[:w*h]) if c==385}
        for key,stance,pos,label,sprite in specs:
            require(stance in floor and abs(pos[0]-stance[0])+abs(pos[1]-stance[1])==1,
                    "Actor outside its approved interaction stance")
            if key=="desk":
                require(stance in connected(floor-{pos},(15,39)), "Receptionist blocks the outdoor approach")
            else:
                require(pos not in floor, "Market actor occupies the boardwalk")
            page=event_page(script=f"PaldeaKofuMarket.run(@event_id,get_character(0),:{key})",sprite=sprite)
            n=actor(ev,pos,("Paldea: "+label+" [QA]").encode(),[page])
            require(page.attrs["@trigger"]==0 and not page.attrs["@through"],"Expected authored interaction")
            evidence[key]={"mapid":mid,"event":n,"pos":pos,"stance":stance}
        raw2=serialize(m,EVENT_CLASSES)
        decoded,_,unchanged=read_cells(raw2)
        require(decoded==m and unchanged==cells,"Events changed an authored tile")
        (out/rel).write_bytes(raw2)
    draw(out)
    script=child(out,"paldea-opening-starter.rb")
    src=ROOT/"qa/paldea_campaign"
    script.write_text(script.read_text(encoding="utf-8")+"\n"+"\n".join((src/n).read_text(encoding="utf-8")
                      for n in ("paldea_kofu_test.rb","paldea_kofu_market.rb")),encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
                if p.name not in {"Map8006.rxdata","Map8007.rxdata"}),"A map outside the two owners changed")
    (out/"kofu-market-receipt.json").write_text(json.dumps({"actors":evidence,"sprites":"original QA stand-ins",
          "auction_budget_game_currency":50000,"portals":0,"engine_tested":False,
          "campaign_installed":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_KOFU_MARKET_STATIC_OK",len(evidence),"no_town_link")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","out"): p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.out)
