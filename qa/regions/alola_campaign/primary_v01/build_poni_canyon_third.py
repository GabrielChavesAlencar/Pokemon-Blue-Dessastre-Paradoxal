"""Build original QA tile geometry for the third canyon gallery, not a traced image."""
import json

W,H=44,34
FLOOR,WALL,WATER=612,425,849
REFERENCE="https://pente.koro-pokemon.com/usum/map-poni-no-daikyoukoku.shtml"
# The USUM diagram shows a curled western throat, a central block chamber,
# a ladder, and a separate northern underground lake. The rectangles are
# authored grid segments in the project's Caves atlas, not reference pixels.
LOWER=[(8,26,12,31),(7,22,14,27),(4,19,13,24),(3,16,18,21),
       (13,16,28,24),(18,19,31,27),(22,24,27,30),(20,17,26,21)]
UPPER=[(19,5,28,12),(22,4,33,9),(26,4,39,11),(31,7,42,13),(33,9,39,13)]
LAKE=[(28,5,34,7),(30,6,38,9),(33,8,40,10),(34,10,37,11)]
PIERS=[(27,6),(28,8),(32,9),(35,6),(37,11)]
ANCHORS=[[9,31],[23,19],[25,17],[23,11],[29,8]]
def art():
    l=[WALL]*(W*H)
    def rect(a,kind):
        x0,y0,x1,y1=a
        for y in range(y0,y1+1):
            for x in range(x0,x1+1): l[y*W+x]=kind
    for a in LOWER+UPPER: rect(a,FLOOR)
    for a in LAKE: rect(a,WATER)
    for x,y in PIERS: l[y*W+x]=FLOOR
    return {"map_id":6110,"parent_id":6079,"scope":"qa-original-functional-third-gallery",
            "source":REFERENCE,"size":[W,H],"anchors":ANCHORS,
            "layers":[l,[0]*(W*H),[0]*(W*H)]}
if __name__=="__main__":
    print(json.dumps(art(),ensure_ascii=False,separators=(",",":")))
