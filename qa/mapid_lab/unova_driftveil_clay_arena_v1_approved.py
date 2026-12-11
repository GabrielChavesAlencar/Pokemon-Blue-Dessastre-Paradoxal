from copy import deepcopy
from hashlib import sha1,sha256
from pathlib import Path
import json,sys

SHA = '34408e3807bdaa058d8c2b49b84a5db5f2c07334113aade6fcad4d1dcf3a41e6'
ART = 'd0049ea056aba99ee657db342c74df6c90130660bed759ace11812b7701b75ea'
BLOB = '0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11'
REV = '82f0c7029596c3f5f99f3c8337d341d18478a70f'
COMPLEX = 'unova:bw:driftveil_gym'

def validate(v,maps):
    assert (v['kind'],v['version'],v['owner'],v['region'],v['place']) == ('private_visual_candidate_only','V1','unova','Unova','Driftveil Gym - bottom arena')
    assert v['map_id'] is None and v['art_sha256'] == ART
    assert v['grid'] == [16,22] and v['tile_px'] == 32
    assert v['dimensions'] == [512,704] == [n*v['tile_px'] for n in v['grid']]
    original = v['original']
    assert original['dimensions'] == [240,336] and original['uniform_comparison_scale'] == 2 and original['canvas_offset_px'] == [16,16]
    assert v['dimensions'] == [2*(n+o) for n,o in zip(original['dimensions'],original['canvas_offset_px'])]
    assert not v['atlas']['resampling']
    assert original['shaft_approved_art_sha256'] == '619f0331fd470770032e6267c0bc45c53ea54c38a65dcb9af17df4b4e1d8b92c'
    assert original['lobby_approved_art_sha256'] == 'b1df271cdf83eb0efcff977c17b6947dd7731a9360e9701268ab854f0582f257'
    g=v['reference_coordinate_space']
    assert set(g)=={'bottom_mine_envelope','upper_dais_rock','upper_dais_floor','west_ore_bank','east_ore_bank','lower_lift_pedestal_terraces','south_central_lift','only_central_staircase','north_crystal_three_prongs','west_crystal_prongs','east_crystal_prongs','side_machines_decorative'}
    assert len(g['bottom_mine_envelope'])==10 and len(g['upper_dais_floor'])==16 and len(g['upper_dais_rock'])==16
    assert g['south_central_lift']==[74,208,167,260]
    assert g['only_central_staircase']==[[108,130],[132,130],[135,214],[105,214]]
    assert len(g['lower_lift_pedestal_terraces'])==4
    assert len(g['north_crystal_three_prongs'])==3 and len(g['west_crystal_prongs'])==3 and len(g['east_crystal_prongs'])==2
    assert max(x for x,y in g['west_ore_bank']) < 105 < 135 < min(x for x,y in g['east_ore_bank'])
    anchors = v['visual_anchors']
    assert set(anchors) == {'arrival_from_shaft_visual_only','central_stair_foot','central_stair_top','leader_placeholder_no_npc'}
    for a in anchors.values():
        assert a['preview_xy'] == [2*n+16 for n in a['original_xy']]
    lift,foot,top,leader = [anchors[k]['original_xy'] for k in ('arrival_from_shaft_visual_only','central_stair_foot','central_stair_top','leader_placeholder_no_npc')]
    assert [lift,foot,top,leader] == [[120,238],[120,206],[120,136],[120,73]]
    assert 74 < lift[0] < 167 and 208 < lift[1] < 260
    assert 130 < top[1] < foot[1] < 214 < lift[1]
    assert 52 < leader[1] < 118 < top[1]
    rt=v['runtime']
    assert set(rt) == {'transfers','new_ids','collision_data','battles','events','items','working_lifts','conveyors','extra_exits','lobby_included','shaft_included','integration'}
    assert not any(rt.values())
    r=v['registry_evidence']
    assert (r['scope'],r['map_id'],r['registry_key'],r['state'],r['ref'],r['blob']) == ('gym_complex_only',4021,COMPLEX,'reserved',REV,BLOB)
    assert maps[COMPLEX]['owner'] == 'unova' and maps[COMPLEX]['state'] == 'reserved'
    assert [k for k,d in maps.items() if d.get('id') == 4021] == [COMPLEX]
    assert [k for k in maps if k.startswith('unova:') and 'driftveil_gym' in k] == [COMPLEX]

raw=Path(__file__).with_name('unova-driftveil-clay-arena-v1-geometry.json').read_bytes()
digest=sha256(raw).hexdigest()
assert digest == SHA, f'Expected exact geometry, got {digest}'
b=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert sha1(f'blob {len(b)}\0'.encode()+b).hexdigest() == BLOB
v,maps=json.loads(raw),json.loads(b)['maps']
validate(v,maps)
mutations = [
    lambda d:d.update(map_id=4021),
    lambda d:d['visual_anchors'].update(extra_door=d['visual_anchors']['arrival_from_shaft_visual_only']),
    lambda d:d['visual_anchors']['central_stair_foot'].update(original_xy=[110,206],preview_xy=[236,428]),
    lambda d:d['reference_coordinate_space'].update(only_central_staircase=[[88,130],[112,130],[115,214],[85,214]]),
    lambda d:d['reference_coordinate_space']['north_crystal_three_prongs'].pop(),
    lambda d:d['runtime'].update(working_lifts=1),
    lambda d:d['runtime'].update(battles=1),
    lambda d:d['runtime'].update(shaft_included=True),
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
print(f'UNOVA_DRIFTVEIL_CLAY_ARENA_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned complex_map=4021 grid=16x22 south_lift_visual_only=1 central_staircase=1 exterior_exits=0 negative_cases={len(mutations)} source_only=true new_transfers=0 geometry={digest} art_ref={ART}')
