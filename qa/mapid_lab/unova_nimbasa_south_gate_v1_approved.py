import hashlib,json,sys
from pathlib import Path
raw=Path(__file__).with_name('unova-nimbasa-south-gate-v1-geometry.json').read_bytes()
digest=hashlib.sha256(raw).hexdigest(); assert digest=='85f6d321bb3a85aa33214159e05a73fc15b51381be768b30d3c639236a2fa886'
v=json.loads(raw); a=v['art']; g=v['geometry_template_coords']; r=v['registry']; n=v['neighbors']
assert v['state']=='visual_preview_only' and v['mapid'] is None and not r['distinct_own_id_found']
assert a['canvas']==[384,576] and a['grid']==[12,18] and a['tile_px']==32 and a['authored_no_retail_raster']
assert g['only_two_doors'] and g['north_to_nimbasa']==[92,22] and g['south_to_route4']==[92,271]
assert 2*g['doors_opposed_same_x']+8==192
assert g['left_bulletin_board'][2]<g['visually_clear_spine'][0]<92<g['visually_clear_spine'][2]<min(x for x,y in g['east_reception'])
assert not any(v[k] for k in ('npc_count','events_added','items_added','transfers_added','collision_new','access_activated'))
assert v['evidence']['story_gate_distinct_from_route5'] and v['evidence']['day_care_bike_event_outside_not_drawn']
b=(Path(sys.argv[1])/'qa/mapid_lab/extended_registry.json').read_bytes()
assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==r['blob']
m=json.loads(b)['maps']; north=[k for k,x in m.items() if x.get('id')==4038]; south=[k for k,x in m.items() if x.get('id')==4049]
assert len(north)==len(south)==1 and 'nimbasa' in north[0] and 'route_4' in south[0].replace('route4','route_4')
assert 'gate' not in north[0] and 'gate' not in south[0] and n['never_reuse_ids']
assert not any(k.startswith('unova:') and ('gate' in k or 'portaria' in k) and ('nimbasa' in k or ('route' in k and ('route_4' in k or 'route4' in k))) for k in m)
assert a['raw_sha256']=='317a0c9c301d688f6dfa13a1f5b80771cab7ee273c3f3114fb2c2659d467098a'
print(f"UNOVA_NIMBASA_SOUTH_GATE_APPROVED_V1_GEOMETRY_QA_OK mapid=unassigned grid=12x18 opposite_doors=2 source_only=true new_transfers=0 geometry={digest} art_ref={a['raw_sha256']}")
