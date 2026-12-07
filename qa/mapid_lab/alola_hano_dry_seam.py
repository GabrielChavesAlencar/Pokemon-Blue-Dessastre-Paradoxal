"""A virtual two-way dry seam for Hano; never writes or activates either map."""
from argparse import ArgumentParser
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import unittest

import alola_hano_beach_dry as beach
import alola_hano_resort_dry as resort
from alola_iki_stage import DIRT, GRASS, TREE, need, read
from alola_trainers_school import audit_palette, map_bytes
from server.ruby_marshal import loads

RID, BID = 6054, 6055
ORIGINS = ((0,0),(46,0))     # QA-only composition, not runtime MapConnections
ROW = 16
EDGES = ((RID,45,ROW),(BID,0,ROW))
STANDS = ((RID,44,ROW),(BID,1,ROW))
WIDTHS = {RID:46,BID:48}
HEIGHTS = {RID:31,BID:34}
EXPECTED = {
    RID:"e95e69e0f3ee4c74e9da4bfd892a485dd307f612da1fb0a85bc58a40ed2f54b6",
    BID:"fa39f6cd1eb8b17dd5161af97c7a75aab6a4ec9fb02593bfb565790bd5f599dc",
}


def step_graph(points, origins):
    """Join orthogonal atlas positions; retain each edge's owning map."""
    o=dict(zip((RID,BID),origins,strict=True))
    positions = {}
    for m,x,y in points:
        xy=x+o[m][0],y+o[m][1]
        need(xy not in positions,"overlapping virtual footprints")
        positions[xy]=(m,x,y)
    graph = {}
    for (x,y),p in positions.items():
        graph[p] = tuple(positions[k] for k in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)) if k in positions)
    return graph


def walk(graph, first):
    seen,todo={first:0},deque([first])
    while todo:
        p=todo.popleft()
        for q in graph[p]:
            if q not in seen:
                seen[q]=seen[p]+1
                todo.append(q)
    return seen


def topology(closed, origins=ORIGINS, opened=EDGES):
    need(origins==((0,0),(WIDTHS[RID],0)),"unexpected alignment or map gap")
    need(tuple(opened)==EDGES and set(opened).isdisjoint(closed),"only the two exact central caps may be modeled")
    for m,x,y in closed:
        need(0<x<WIDTHS[m]-1 and 0<y<HEIGHTS[m]-1,"live border was opened")
    closed_graph=step_graph(closed,origins)
    for stand in STANDS:
        own = {p for p in closed if p[0]==stand[0]}
        need(own==walk(closed_graph,stand).keys(),"existing walks disconnected or seam already active")
    virtual=set(closed)|set(opened)
    simulated=step_graph(virtual,origins)
    cross={(p,q) for p,ns in simulated.items() for q in ns if p[0]!=q[0]}
    need(cross=={EDGES,EDGES[::-1]},"expected one reciprocal border edge only")
    path=(STANDS[0],EDGES[0],EDGES[1],STANDS[1])
    need(all(q in simulated[p] and p in simulated[q] for p,q in zip(path,path[1:])),"contact faces away or impassable")
    a,b=(walk(simulated,stand) for stand in STANDS)
    need(a.keys()==virtual==b.keys() and a[STANDS[1]]==b[STANDS[0]]==3,
         "virtual step loses terrain or fails round trip")
    return path,a,b


def receipt(source=None):
    resort.identities()
    rl,bl=resort.build(),beach.build()
    beach.inspect(bl)
    resort.inspect(rl)
    rd=set(resort.geometry()[0])
    bd=set(beach.geometry()[0])
    points={(RID,*p) for p in rd}|{(BID,*p) for p in bd}
    source=source.resolve(strict=True) if source is not None else None
    slot=1
    if source is not None:
        native=loads(read(source,"Data/MapInfos.rxdata"))
        need(5 in native and set((RID,BID)).isdisjoint(native) and
             all(not (source/f"Data/Map{m}.rxdata").exists() for m in (RID,BID)),
             "dry references unexpectedly have installed ownership")
        slot=loads(read(source,"Data/Map005.rxdata")).attrs["@tileset_id"]
        tables=loads(read(source,"Data/Tilesets.rxdata"))
    authored={RID:rl,BID:bl}
    scratch={}
    for m,x,y in EDGES:
        layers=authored[m]
        w,h=WIDTHS[m],HEIGHTS[m]
        k=y*w+x
        inward=([x-2,x-1] if m==RID else [x+1,x+2])
        need((layers[0][k],layers[1][k],layers[2][k])==(GRASS,TREE,0) and
             all((layers[0][i+j*w],layers[1][i+j*w],layers[2][i+j*w])==(DIRT,0,0)
                 for i in inward for j in range(ROW-1,ROW+2)), "center cap or three-wide dry mouth changed")
        encoded=map_bytes({"size":(w,h)},layers,slot)
        a=loads(encoded).attrs
        need(sha256(encoded).hexdigest()==EXPECTED[m] and a["@events"]=={} and
             a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"],
             "exact closed map fingerprint changed")
        # A counterfactual held in memory only. Never encode or stage these layers.
        example=[layer[:] for layer in layers]
        example[0][k],example[1][k]=DIRT,0
        need([(j,i) for j in range(3) for i,(p,q) in enumerate(zip(layers[j],example[j],strict=True)) if p!=q]
             ==[(0,k),(1,k)],"nonlocal change in hypothetical geometry")
        scratch[m]=example
    path,from_resort,from_beach=topology(points)
    if source is not None:
        roof,all_walls=beach.ROOF,beach.geometry()[2]
        resort_wall,_dry,_paint,_steps=resort.inspect(rl)
        basalt={RID:set(resort_wall),BID:set(all_walls)-roof}
        for m,x,y in EDGES:
            blocked=basalt[m]
            audit_palette(source,tables,slot,{"size":(WIDTHS[m],HEIGHTS[m])},authored[m],blocked)
            audit_palette(source,tables,slot,{"size":(WIDTHS[m],HEIGHTS[m])},scratch[m],blocked-{(x,y)})
    need(all(authored[m][1][y*WIDTHS[m]+x]==TREE for m,x,y in EDGES) and
         (rl[1][16*WIDTHS[RID]],rl[0][16*WIDTHS[RID]])==(TREE,GRASS),"an original cap was altered")
    return {"refs":[RID,BID],"strict_closed_map_sha256":EXPECTED,
            "test_only_atlas_translation":ORIGINS,"local_contact_width":3,"virtual_opening_width":1,
            "counterfactual_path":path,"contact_steps_each_way":3,
            "steps_crossing_to_west_and_east_landmarks":[from_beach[(RID,*resort.WEST)],
                                                          from_resort[(BID,*beach.LANDMARKS[3])]],
            "walkable_each_side_when_closed":[len(rd),len(bd)],"reachable_in_simulation":len(points)+2,
            "actual_mask_cells_each_version":sum(WIDTHS[m]*HEIGHTS[m] for m in (RID,BID)) if source else 0,
            "native":False,"active_connections":0,"new_ids":0,"events":0,"asset_imports":0,
            "writes_to_maps":0,"installed":False}


class HanoSeamChecks(unittest.TestCase):
    def setUp(self):
        self.points={(RID,*p) for p in resort.geometry()[0]}|{(BID,*p) for p in beach.geometry()[0]}

    def test_exact_facing_pair_and_reverse(self):
        r=receipt()
        self.assertEqual(r["counterfactual_path"],(STANDS[0],*EDGES,STANDS[1]))
        self.assertEqual(r["walkable_each_side_when_closed"],[318,656])
        self.assertEqual((r["reachable_in_simulation"],r["contact_steps_each_way"]),(976,3))
        self.assertEqual(r["round_trip_steps_to_west_and_east_landmarks"],[46,49])

    def test_reject_gap_overlap_or_misaligned_shore(self):
        for origin in ((45,0),(47,0),(46,1),(46,-1)):
            with self.subTest(origin=origin),self.assertRaisesRegex(ValueError,"alignment"):
                topology(self.points,((0,0),origin))

    def test_reject_wider_shifted_single_or_import_side(self):
        for pair in (EDGES+((RID,45,15),),((RID,45,15),(BID,0,15)),EDGES[:1],((RID,0,16),EDGES[1])):
            with self.subTest(pair=pair),self.assertRaisesRegex(ValueError,"two exact central"):
                topology(self.points,opened=pair)

    def test_existing_outlet_rejected(self):
        with self.assertRaisesRegex(ValueError,"live border"):
            topology(self.points|{(RID,45,15)})
        with self.assertRaisesRegex(ValueError,"two exact central"):
            topology(self.points|{EDGES[0]})

    def test_no_changes_to_authored_candidate_bytes(self):
        r=receipt()
        self.assertEqual(r["strict_closed_map_sha256"],EXPECTED)
        self.assertFalse(r["installed"] or r["native"] or r["active_connections"] or r["new_ids"] or
                         r["events"] or r["asset_imports"] or r["writes_to_maps"])


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--frlg",type=Path)
    args=parser.parse_args()
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(HanoSeamChecks)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_HANO_DRY_SEAM_QA_OK "+json.dumps(receipt(args.frlg),sort_keys=True))
