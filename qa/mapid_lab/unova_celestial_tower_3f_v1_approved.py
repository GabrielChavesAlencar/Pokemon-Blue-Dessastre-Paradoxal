from copy import deepcopy
from hashlib import sha1,sha256
from pathlib import Path
import json,sys

SHA='070cadcc59ca591e0db276bcf2e14d9c50efb2d9d307a234089a2c5664df1ba7'
ART='11cf8afd8c234e49a4b242bccce2a06611da6281f4523c47cb99b95ed9a5389e'
BLOB='0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11'
REV='82f0c7029596c3f5f99f3c8337d341d18478a70f'
COMPLEX='unova:bw:celestial_tower'

def validate(v,maps):
    assert (v['kind'],v['version'],v['owner'],v['region'],v['place'])==('private_visual_candidate_only','V1','unova','Unova','Celestial Tower 3F')
    assert v['map_id'] is None and v['art_sha256']==ART
    assert v['grid']==[22,25] and v['tile_px']==32
    assert v['dimensions']==[704,800]==[n*v['tile_px'] for n in v['grid']]
    o=v['original']
    assert o['dimensions']==[343,389] and o['uniform_comparison_scale']==2 and o['canvas_offset_px']==[9,11]
    assert v['dimensions']==[2*(n+d) for n,d in zip(o['dimensions'],o['canvas_offset_px'])]
    assert not v['atlas']['resampling']
    g=v['reference_coordinate_space']
    assert len(g['tower_shell'])==16 and len(g['floor'])==26
    assert g['down_stair_opening']==[111,189,170,231]
    outer,inner=g['up_stair_west_outer'],g['up_stair_west_inner']
    assert len(outer)==17 and len(inner)==19
    assert outer[0]==[145,366] and outer[-1]==[191,-2]
    assert inner[0]==[155,334] and inner[-1]==[324,18]
    assert all(a[1]>b[1] for path in (outer,inner) for a,b in zip(path,path[1:]))
    assert min(x for x,y in outer)==11 and min(x for x,y in inner)==83
    assert len(g['stair_top_opening'])==13 and g['stair_top_opening'][:2]==[[182,0],[320,0]]
    assert len(g['free_stair_posts'])==4 and len(g['wall_arc_levels'])==3
    memorials=g['memorial_top_left_xy']
    assert g['memorial_count']==len(memorials)==len({tuple(p) for p in memorials})==15
    bands=[[p for p in memorials if lo<=p[1]<=hi] for lo,hi in ((197,197),(232,232),(276,277),(312,312))]
    assert [len(row) for row in bands]==g['north_to_south_memorial_bands']==[5,4,5,1]
    a=v['visual_anchors']
    expected={'return_to_2f_behind_memorials':[157,203],'ascending_west_flight_foot':[136,348],
        'higher_stairwest_angular_cut':[174,36],'right_gallery_lane':[318,273]}
    assert set(a)==set(expected)
    for k,p in expected.items():
        assert a[k]['original_xy']==p and a[k]['preview_xy']==[2*p[0]+9,2*p[1]+11]
    down,foot,head,gallery=[a[k]['original_xy'] for k in expected]
    x1,y1,x2,y2=g['down_stair_opening']
    assert x1<down[0]<x2 and y1<down[1]<y2
    assert head[1]<down[1]<gallery[1]<foot[1] and foot[0]<down[0]<gallery[0]
    assert inner[0][1]<foot[1]<outer[0][1]
    assert v['remaining_floors_not_drawn']==['4F','roof with bell']
    assert len(v['story_sequence_reference_only'])==3
    rt=v['runtime']
    assert set(rt)=={'transfers','new_ids','collision_data','battles','events','items','activated_staircases','other_floors_drawn','b2w2_specific_content','integration'}
    assert not any(rt.values())
    r=v['registry_evidence']
    assert (r['scope'],r['map_id'],r['registry_key'],r['state'],r['ref'],r['blob'])==('tower_complex_only',4012,COMPLEX,'reserved',REV,BLOB)
    assert maps[COMPLEX]['owner']=='unova' and maps[COMPLEX]['state']=='reserved'
    assert [k for k,d in maps.items() if d.get('id')==4012]==[COMPLEX]
    assert [k for k in maps if k.startswith('unova:') and 'celestial_tower' in k]==[COMPLEX]

raw=Path(__file__).with_name('unova-celestial-tower-3f-v1-geometry.json').read_bytes()
digest=sha256(raw).hexdigest()
assert digest==SHA,f'Expected exact geometry, got {digest}'
b=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==BLOB
v,maps=json.loads(raw),json.loads(b)['maps']
validate(v,maps)
mutations=[
    lambda d:d.update(map_id=4012),
    lambda d:d['visual_anchors'].update(exterior_door=d['visual_anchors']['return_to_2f_behind_memorials']),
    lambda d:d['visual_anchors']['ascending_west_flight_foot'].update(original_xy=[256,348],preview_xy=[521,707]),
    lambda d:d['reference_coordinate_space']['memorial_top_left_xy'].pop(),
    lambda d:d['reference_coordinate_space']['memorial_top_left_xy'].__setitem__(0,[102,232]),
    lambda d:d['runtime'].update(activated_staircases=1),
    lambda d:d['runtime'].update(transfers=1),
    lambda d:d['runtime'].update(other_floors_drawn=1),
]
for mutate in mutations:
    wrong=deepcopy(v)
    mutate(wrong)
    try:
        validate(wrong,maps)
    except AssertionError:
        pass
    else:
        raise AssertionError('Reject altered geometry or scope')
print(f'UNOVA_CELESTIAL_TOWER_3F_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned complex_map=4012 grid=22x25 down_to_2f=1 curved_west_up_to_4f=1 memorials=15 memorial_bands=5,4,5,1 exterior_exits=0 negative_cases={len(mutations)} source_only=true new_transfers=0 geometry={digest} art_ref={ART}')
