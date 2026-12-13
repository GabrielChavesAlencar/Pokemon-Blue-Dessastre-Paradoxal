"""Author the Shady House roof in native Kanto tiles, from USUM visual references.
The gameplay capture is comparison-only: no reference pixels enter the map.
"""
from hashlib import sha256
import json

W,H=44,21
MAP=6105
FILL=384
SPAWN=(10,12)
BALCONY_DOOR=(10,11)
WINDOW=(34,8)
WINDOW_FLOOR=(34,9)
ROPE=(38,14)
STICKER=(5,13)
RAILING=(2220,2221,2222,2223)
RED_TOP=(2280,2281,2282,2283,2284)
RED_LOWER=(2328,2329,2330,2331,2332)
ART_SOURCE="https://www.gamerguides.com/assets/media/17/134/pokemon_usum_totem_sticker_084.jpg"
LAYOUT_SOURCE="https://www.gamerguides.com/pokemon-ultra-sun-moon/guide/walkthrough/ulaula-island/shady-house"

def matrix():
    z=[[FILL]*(W*H),[0]*(W*H),[0]*(W*H)]
    def p(x,y,n,layer=0):
        z[layer][x+y*W]=n
    # Gray masonry and the red roof on either side frame the traversable
    # veranda. Mask 15 slate under the lantern props keeps the walls solid.
    # The central span is roof of the same mansion, not a second building.
    # It remains a solid lower level beneath the plank layer.
    for y in range(7,18):
        for x in range(13,31):
            if y<9 and x in (13,14,29,30):
                continue
            p(x,y,RED_TOP[0] if x==13 else RED_TOP[-1] if x==30 else RED_TOP[2])
    for x in range(13,31):
        p(x,17,RED_LOWER[0] if x==13 else RED_LOWER[-1] if x==30 else RED_LOWER[2])
    bays=[(2,17,4,11),(26,42,3,14)]
    for left,right,top,last in bays:
        for y in range(top,last+1):
            for x in range(left,right+1):
                if y==top and (x<left+2 or x>right-2):
                    continue
                if y<=top+2:
                    p(x,y,RED_TOP[0] if x==left else RED_TOP[-1] if x==right else RED_TOP[2])
                elif y==top+3:
                    p(x,y,RED_LOWER[0] if x==left else RED_LOWER[-1] if x==right else RED_LOWER[2])
                else:
                    p(x,y,RAILING[(x-left)%len(RAILING)])
    # Three panes on the west, a rounded gray facade near the starting door,
    # another pane line on the east wing.
    for x in (4,7,13,15,29,31,36,38):
        y=9 if x<18 else 7
        p(x,y,2240)
        p(x+1,y,2241)
    for x in range(6,16):
        p(x,11,RAILING[(x-6)%len(RAILING)])
    p(*BALCONY_DOOR,2242)
    # The curved balcony starts wide, bows left at the sticker, and narrows
    # to two old wood planks above the gap before the east roof.
    for y,left,right in ((12,7,14),(13,5,15),(14,6,15),(15,8,15)):
        for x in range(left,right+1):
            p(x,y,777)
        p(left-1,y,2220)
        if y<14:
            p(right+1,y,2223)
    for x in range(7,16):
        p(x,16,RAILING[(x-7)%len(RAILING)])
    p(4,13,2257)
    for x in range(16,28):
        p(x,14,726)
        p(x,15,739 if x in (20,24,27) else 726)
    # Plank platform on the east, under the open second-floor window.
    for x in range(28,40):
        for y in range(13,16):
            p(x,y,726 if y>13 else 740)
    for x in range(32,37):
        for y in range(9,14):
            p(x,y,726 if x in (33,35) else 739)
    p(*WINDOW,2225)
    for x in range(28,40):
        p(x,16,RAILING[(x-28)%len(RAILING)])
    p(40,14,2223)
    p(40,15,2223)
    # Railing fixes and distant gutter trim don’t occupy a route tile.
    for y in range(9,13):
        p(37,y,2223)
    return {
      "map_id":MAP,"parent_id":6070,"name":"Shady House — varanda e telhado","edition_base":"USUM",
      "size":[W,H],"tile_px":32,"tileset":"Kanto FRLG Outside","layers":z,
      "reference_visual":ART_SOURCE,"reference_walkthrough":LAYOUT_SOURCE,"functional_transfers":False,
      "visual_anchors":[
        {"name":"Porta da varanda","tile":list(BALCONY_DOOR)},
        {"name":"Adesivo a oeste","tile":list(STICKER)},
        {"name":"Tábuas sobre o vão","tile":[20,14]},
        {"name":"Escape Rope a leste","tile":list(ROPE)},
        {"name":"Janela rumo ao quarto","tile":list(WINDOW)},
      ],
    }

def encode():
    return (json.dumps(matrix(),ensure_ascii=False,separators=(",",":"))+"\n").encode("utf-8")

if __name__=="__main__":
    import sys
    sys.stdout.buffer.write(encode())
