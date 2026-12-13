import hashlib,json,sys
from pathlib import Path
raw=Path(__file__).with_name('unova-striaton-fennel-v1-geometry.json').read_bytes()
digest=hashlib.sha256(raw).hexdigest(); assert digest=='5d56b416dd1810e7a295807f91763aeabee84b6b8d62121388b0649d0aebdc1f'
v=json.loads(raw); a=v['art']; geo=v['geometry_bbox_half_open_px']
assert v['schema']=='unova-private-authored-visual-v1' and v['mapid'] is None
assert a['per_floor_grid']==[16,12] and a['per_floor_canvas_px']==[512,384] and a['native_tile_px']==32
assert a['two_panel_canvas_px']==[1056,384] and not a['tile_stretch']
assert not any(v['activity'].values())
low,up=geo['ground'],geo['upper']
assert low['plan_offset']==[0,0] and up['plan_offset']==[544,0]
assert geo['fennel_and_amanita_same_upper_floor'] and geo['cut_hm_earlier_and_cgear_reward_after_dreamyard_same_visual_room']
x,y,x2,y2=low['south_main_entrance_mat']; left,right=low['south_pot_columns']
assert left<x<x2<right and 330<y<y2<384
foot,land=low['stair_foot_to_landing']; assert foot[0]<land[0] and foot[1]>land[1]
assert up['no_exterior_exit'] and up['machine_west_bbox'][2]<up['return_stair_opening_north'][0]<up['conversation_rug_east'][0]
p=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert hashlib.sha1(f'blob {len(p)}\0'.encode()+p).hexdigest()==v['registry']['blob']
m=json.loads(p)['maps']
assert not any('fennel' in k.lower() or 'amanita' in k.lower() for k in m)
assert m['unova:bw:striaton_city']['id']==4066 and m['unova:bw:striaton_gym']['id']==4067
assert a['raw_sha256']=='efd5a01f81dd7dfbc49563ecad7cd6466b8b90ef98cc6ab99ec8c82f73c1d867'
print(f"UNOVA_STRIATON_FENNEL_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned floors=2 grid_per_floor=16x12 south_exit=1 source_only=true new_transfers=0 geometry={digest} art_ref={a['raw_sha256']}")
