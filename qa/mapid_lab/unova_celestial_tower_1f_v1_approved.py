from copy import deepcopy
from hashlib import sha1,sha256
from pathlib import Path
import json,sys

SHA='ad5a9ab9097c79b452777a74f215bb0af1cf8acdc5f55e8a9b63a18d5b4e7052'
ART='b427f1189ed1c6b3f6214dee247bb22c0bc6773ff6bbfa10ddcd0294074f30e3'
BLOB='0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11'
REV='82f0c7029596c3f5f99f3c8337d341d18478a70f'
COMPLEX='unova:bw:celestial_tower'

def validate(v,maps):
    assert (v['kind'],v['version'],v['owner'],v['region'],v['place']) == ('private_visual_candidate_only','V1','unova','Unova','Celestial Tower 1F')
    assert v['map_id'] is None and v['art_sha256'] == ART
    assert v['grid'] == [28,28] and v['tile_px'] == 32
    assert v['dimensions'] == [896,896] == [n*v['tile_px'] for n in v['grid']]
    o=v['original']
    assert o['dimensions'] == [435,440] and o['uniform_comparison_scale'] == 2 and o['canvas_offset_px'] == [13,8]
    assert v['dimensions'] == [2*(n+d) for n,d in zip(o['dimensions'],o['canvas_offset_px'])]
    assert not v['atlas']['resampling']
    g=v['reference_coordinate_space']
    assert len(g['tower_shell'])==17 and len(g['circular_floor'])==25
    assert g['circular_floor'][16:20]==[[253,417],[252,433],[183,433],[183,417]]
    outer,inner=g['curved_west_stair_outer'],g['curved_west_stair_inner']
    assert len(outer)==len(inner)==13
    assert all(ox<ix for (ox,_),(ix,_) in zip(outer,inner))
    assert all(a[1]>b[1] for path in (outer,inner) for a,b in zip(path,path[1:]))
    assert outer[0]==[112,402] and inner[0]==[161,366] and outer[-1]==[127,-12] and inner[-1]==[226,-10]
    banks=g['memorial_two_banks_boxes']
    assert len(banks)==8
    assert banks==[[x,y,66,29] for x in (120,250) for y in (213,247,282,316)]
    assert len(g['wall_arc_levels'])==3 and len(g['column_positions'])==10
    a=v['visual_anchors']
    expected={
        'only_south_entry_to_route_7':[218,420],
        'first_stair_tread_southwest':[135,380],
        'stair_leading_up_to_2f_northwest':[170,11],
        'clear_center_aisle':[217,286],
    }
    assert set(a)==set(expected)
    for k,p in expected.items():
        assert a[k]['original_xy']==p
        assert a[k]['preview_xy']==[p[0]*2+13,p[1]*2+8]
    south,foot,head,aisle=[a[k]['original_xy'] for k in expected]
    assert 183<south[0]<252 and 417<south[1]<433
    assert outer[0][0]<foot[0]<inner[0][0] and inner[0][1]<foot[1]<outer[0][1]
    assert head[1]<aisle[1]<foot[1]<south[1] and head[0]<aisle[0]
    assert banks[0][0]+banks[0][2] < aisle[0] < banks[4][0]
    assert g['center_stone_elliptic_inset']==[188,270,246,316]
    assert v['remaining_floors_not_drawn']==['2F','3F','4F','roof with bell']
    assert len(v['story_sequence_reference_only'])==5
    rt=v['runtime']
    assert set(rt)=={'transfers','new_ids','collision_data','battles','events','items','activated_staircases','other_floors_drawn','b2w2_specific_content','integration'}
    assert not any(rt.values())
    r=v['registry_evidence']
    assert (r['scope'],r['map_id'],r['registry_key'],r['state'],r['ref'],r['blob']) == ('tower_complex_only',4012,COMPLEX,'reserved',REV,BLOB)
    assert maps[COMPLEX]['owner']=='unova' and maps[COMPLEX]['state']=='reserved'
    assert [k for k,d in maps.items() if d.get('id')==4012]==[COMPLEX]
    assert [k for k in maps if k.startswith('unova:') and 'celestial_tower' in k]==[COMPLEX]

raw=Path(__file__).with_name('unova-celestial-tower-1f-v1-geometry.json').read_bytes()
digest=sha256(raw).hexdigest()
assert digest==SHA,f'Expected exact geometry, got {digest}'
b=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==BLOB
v,maps=json.loads(raw),json.loads(b)['maps']
validate(v,maps)
mutations=[
    lambda d:d.update(map_id=4012),
    lambda d:d['visual_anchors'].update(east_entrance=d['visual_anchors']['only_south_entry_to_route_7']),
    lambda d:d['visual_anchors']['stair_leading_up_to_2f_northwest'].update(original_xy=[275,11],preview_xy=[563,30]),
    lambda d:d['reference_coordinate_space']['memorial_two_banks_boxes'].pop(),
    lambda d:d['reference_coordinate_space']['memorial_two_banks_boxes'][4].__setitem__(0,185),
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
print(f'UNOVA_CELESTIAL_TOWER_1F_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned complex_map=4012 grid=28x28 exterior_south=1 west_curved_stair=1 memorials=8 paired_rows=4 negative_cases={len(mutations)} source_only=true new_transfers=0 geometry={digest} art_ref={ART}')
