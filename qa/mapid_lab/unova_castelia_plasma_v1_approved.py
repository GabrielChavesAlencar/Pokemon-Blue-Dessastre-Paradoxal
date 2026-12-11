import hashlib,json,sys
from pathlib import Path
raw=Path(__file__).with_name('unova-castelia-plasma-v1-geometry.json').read_bytes()
digest=hashlib.sha256(raw).hexdigest(); assert digest=='a68daf3a1f0977ed9998367c4be60f196c9bd5aa9cec3a2064fe120119426713'
v=json.loads(raw); g=v['geometry']; r=v['registry']
assert v['mapid'] is None and v['state']=='preview_only_not_in_game'
assert g['grid']==[16,12] and g['canvas']==[512,384] and g['tile']==[32,32]
assert not v['atlas']['stretch'] and not v['evidence']['retail_pixels_raw']
x,y=g['south_entry_only']; west,east=g['paired_south_pot_centers']; m=g['front_mat']
assert west[0]<m[0]<x<m[2]<east[0] and m[1]<y<m[3] and g['south_exit_same_as_entry']
assert max(p[0] for p in g['west_L_counter'])<g['open_middle_visual_bbox'][0]<x<g['open_middle_visual_bbox'][2]<min(p[0] for p in g['east_two_tables'])
assert len(g['east_two_tables'])==2 and len(g['east_stool_centers'])==8 and g['north_inactive_blue_elevator'][3]<g['open_middle_visual_bbox'][1]
assert not any((v['event_count'],v['new_warp_count'],v['active_elevator'],v['pickup'],v['pokemon_actor'],r['reuse_other_mapid']))
b=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==r['blob']
db=json.loads(b)['maps']; castelia=[(k,x['id']) for k,x in db.items() if k.startswith('unova:') and 'castelia' in k]
assert not any('plasma' in k or 'hideout' in k for k,_ in castelia)
assert 4010 in {i for _,i in castelia} and 4011 in {i for _,i in castelia} and r['hideout_not_registered']
assert v['art_sha256']=='8dc1b942779e2ce5f9e06754e8a6e491a559cfcf060b5170ed54f1f7ee0980c3'
print(f"UNOVA_CASTELIA_PLASMA_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned grid=16x12 tables=2 south_exit=1 elevator_active=0 source_only=true new_transfers=0 geometry={digest} art_ref={v['art_sha256']}")
