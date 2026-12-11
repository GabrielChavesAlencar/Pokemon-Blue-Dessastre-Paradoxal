from copy import deepcopy
from hashlib import sha1,sha256
from pathlib import Path
import json,sys

SHA = 'f4794ba46627dc29874b2bca76d33372b9793a1b0e1811e2b2db90ed1fe3710e'
ART = 'b1df271cdf83eb0efcff977c17b6947dd7731a9360e9701268ab854f0582f257'
SHAFT_ART = '619f0331fd470770032e6267c0bc45c53ea54c38a65dcb9af17df4b4e1d8b92c'
BLOB = '0c29d14bc07f8784ca8d1ba6d25fbb6d346a3b11'
REV = '82f0c7029596c3f5f99f3c8337d341d18478a70f'
COMPLEX = 'unova:bw:driftveil_gym'

def validate(v,maps):
    assert (v['kind'],v['version'],v['owner'],v['region'],v['place']) == ('private_visual_candidate_only','V1','unova','Unova','Driftveil Gym - entrance lobby')
    assert v['map_id'] is None and v['art_sha256'] == ART and ART != SHAFT_ART
    assert v['grid'] == [21,22] and v['tile_px'] == 32
    assert v['dimensions'] == [672,704] == [n*v['tile_px'] for n in v['grid']]
    original = v['original']
    assert original['dimensions'] == [320,336] and original['uniform_comparison_scale'] == 2 and original['canvas_offset_px'] == [16,16]
    assert v['dimensions'] == [2*(n+o) for n,o in zip(original['dimensions'],original['canvas_offset_px'])]
    assert original['shaft_approved_art_sha256'] == SHAFT_ART and not v['atlas']['resampling']
    g = v['reference_coordinate_space']
    assert len(g['outer_shell']) == 14 and len(g['floor']) == 8
    assert g['floor'][3:7] == [[178,316],[178,328],[142,328],[142,316]]
    assert g['central_carpet'] == [[142,185],[178,185],[178,329],[142,329]]
    anchors = v['visual_anchors']
    assert set(anchors) == {'only_south_entry_to_driftveil','central_runner','north_lift_for_shaft_visual_only','guide_placeholder_no_npc'}
    for a in anchors.values():
        assert a['preview_xy'] == [2*n+16 for n in a['original_xy']]
    south,runner,north = [anchors[k]['original_xy'] for k in ('only_south_entry_to_driftveil','central_runner','north_lift_for_shaft_visual_only')]
    assert south == [160,325] and runner == [160,257] and north == [160,157]
    assert 142 < south[0] < 178 and 316 < south[1] < 328
    assert g['north_lift'] == [107,132,212,188] and 132 < north[1] < 188
    assert g['north_lift_up_panel'] == [124,128] and g['north_lift_down_panel'] == [198,128]
    assert g['north_lift_up_panel'][0] < north[0] < g['north_lift_down_panel'][0]
    assert len(g['glass_panel_columns']) == 7 and len(g['glass_panel_rows']) == 3
    assert len(g['five_picture_frames']) == 5
    assert g['gold_statue_bases'] == [[105,213],[216,213]] and g['side_plants'] == [[49,123],[271,123]]
    assert max(x for x,y in g['reception_west_l_counter']) < 142 < 178 < g['east_table'][0]
    assert all(seat[0] > 178 for seat in g['seating'])
    rt=v['runtime']
    assert set(rt) == {'transfers','new_ids','collision_data','battles','events','items','working_lifts','conveyors','shaft_included','arena_included','integration'}
    assert not any(rt.values())
    r=v['registry_evidence']
    assert (r['scope'],r['map_id'],r['registry_key'],r['state'],r['ref'],r['blob']) == ('gym_complex_only',4021,COMPLEX,'reserved',REV,BLOB)
    assert maps[COMPLEX]['owner'] == 'unova' and maps[COMPLEX]['state'] == 'reserved'
    assert [k for k,d in maps.items() if d.get('id') == 4021] == [COMPLEX]
    assert [k for k in maps if k.startswith('unova:') and 'driftveil_gym' in k] == [COMPLEX]

raw=Path(__file__).with_name('unova-driftveil-clay-lobby-v1-geometry.json').read_bytes()
digest=sha256(raw).hexdigest()
assert digest == SHA, f'Expected exact geometry, got {digest}'
b=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert sha1(f'blob {len(b)}\0'.encode()+b).hexdigest() == BLOB
v,maps=json.loads(raw),json.loads(b)['maps']
validate(v,maps)
mutations = [
    lambda d:d.update(map_id=4021),
    lambda d:d['visual_anchors'].update(north_exterior_door=d['visual_anchors']['north_lift_for_shaft_visual_only']),
    lambda d:d['visual_anchors']['only_south_entry_to_driftveil'].update(original_xy=[175,325],preview_xy=[366,666]),
    lambda d:d['reference_coordinate_space'].update(north_lift_up_panel=[198,128]),
    lambda d:d['reference_coordinate_space']['five_picture_frames'].pop(),
    lambda d:d['runtime'].update(working_lifts=1),
    lambda d:d['runtime'].update(shaft_included=True),
    lambda d:d['runtime'].update(arena_included=True),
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
print(f'UNOVA_DRIFTVEIL_CLAY_LOBBY_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned complex_map=4021 grid=21x22 south_exterior=1 north_lift_visual_only=1 picture_frames=5 negative_cases={len(mutations)} source_only=true new_transfers=0 geometry={digest} art_ref={ART}')
