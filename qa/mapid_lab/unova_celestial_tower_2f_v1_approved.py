from copy import deepcopy
from hashlib import sha1,sha256
from pathlib import Path
from collections import Counter
import json,sys

SHA='1d565fbe40559ad7a0ef30e14816cf03506df0c72f45384751b166f5a94e4d61'
ART='73774ba1065d62dfd692b737ed32b5b0eb4da7ae44a88f2306cc0e79b4191e2f'
BLOB='0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11'
REV='82f0c7029596c3f5f99f3c8337d341d18478a70f'
COMPLEX='unova:bw:celestial_tower'

def validate(v,maps):
    assert (v['kind'],v['version'],v['owner'],v['region'],v['place']) == ('private_visual_candidate_only','V1','unova','Unova','Celestial Tower 2F')
    assert v['map_id'] is None and v['art_sha256'] == ART
    assert v['grid'] == [25,26] and v['tile_px'] == 32
    assert v['dimensions'] == [800,832] == [n*v['tile_px'] for n in v['grid']]
    o=v['original']
    assert o['dimensions']==[385,400] and o['uniform_comparison_scale']==2 and o['canvas_offset_px']==[15,16]
    assert v['dimensions']==[2*(n+d) for n,d in zip(o['dimensions'],o['canvas_offset_px'])]
    assert not v['atlas']['resampling']
    g=v['reference_coordinate_space']
    assert len(g['tower_shell'])==16 and len(g['floor'])==26
    assert g['down_stair_opening']==[211,347,262,384]
    rear,front=g['up_stair_east_rear'],g['up_stair_east_front']
    assert len(rear)==len(front)==8
    assert rear[0]==[183,155] and front[0]==[183,190] and rear[-1]==front[-1]==[369,169]
    assert all(a[0]<b[0] for line in [rear,front] for a,b in zip(line,line[1:]))
    assert all(a[1]<b[1] for a,b in zip(rear[:-1],front[:-1]))
    assert len(g['tread_outer_dense_xy'])==len(g['tread_inner_dense_xy'])==92
    assert g['tread_outer_dense_xy']!=g['tread_inner_dense_xy']
    memorials=g['memorial_top_left_xy']
    assert g['memorial_count']==len(memorials)==len({tuple(p) for p in memorials})==23
    assert Counter(y for x,y in memorials)=={186:2,187:1,221:6,254:5,289:7,324:2}
    a=v['visual_anchors']
    expected={
        'return_to_1f_southern_stair_opening':[235,350],
        'ascending_east_curved_flight':[345,175],
        'stair_upper_cut_toward_3f':[182,153],
        'south_aisle_between_tomb_banks':[192,344],
    }
    assert set(a)==set(expected)
    for k,p in expected.items():
        assert a[k]['original_xy']==p
        assert a[k]['preview_xy']==[2*p[0]+15,2*p[1]+16]
    down,flight,upper,aisle=[a[k]['original_xy'] for k in expected]
    x1,y1,x2,y2=g['down_stair_opening']
    assert x1<down[0]<x2 and y1<down[1]<y2
    assert upper[1]<flight[1]<aisle[1]<down[1] and flight[0]>down[0]
    assert v['remaining_floors_not_drawn']==['3F','4F','roof with bell']
    assert len(v['story_sequence_reference_only'])==4
    rt=v['runtime']
    assert set(rt)=={'transfers','new_ids','collision_data','battles','events','items','activated_staircases','other_floors_drawn','b2w2_specific_content','integration'}
    assert not any(rt.values())
    r=v['registry_evidence']
    assert (r['scope'],r['map_id'],r['registry_key'],r['state'],r['ref'],r['blob'])==('tower_complex_only',4012,COMPLEX,'reserved',REV,BLOB)
    assert maps[COMPLEX]['owner']=='unova' and maps[COMPLEX]['state']=='reserved'
    assert [k for k,d in maps.items() if d.get('id')==4012]==[COMPLEX]
    assert [k for k in maps if k.startswith('unova:') and 'celestial_tower' in k]==[COMPLEX]

raw=Path(__file__).with_name('unova-celestial-tower-2f-v1-geometry.json').read_bytes()
digest=sha256(raw).hexdigest()
assert digest==SHA,f'Expected exact geometry, got {digest}'
b=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==BLOB
v,maps=json.loads(raw),json.loads(b)['maps']
validate(v,maps)
mutations=[
    lambda d:d.update(map_id=4012),
    lambda d:d['visual_anchors'].update(exterior_door=d['visual_anchors']['return_to_1f_southern_stair_opening']),
    lambda d:d['visual_anchors']['ascending_east_curved_flight'].update(original_xy=[85,175],preview_xy=[185,366]),
    lambda d:d['reference_coordinate_space']['memorial_top_left_xy'].pop(),
    lambda d:d['reference_coordinate_space']['memorial_top_left_xy'].__setitem__(0,[86,186]),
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
print(f'UNOVA_CELESTIAL_TOWER_2F_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned complex_map=4012 grid=25x26 south_down_to_1f=1 curved_east_up_to_3f=1 memorials=23 exterior_exits=0 negative_cases={len(mutations)} source_only=true new_transfers=0 geometry={digest} art_ref={ART}')
