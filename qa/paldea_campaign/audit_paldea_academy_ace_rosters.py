"""Audit the 12 research-team identities, without emitting a PBS team or actor bindings."""
from collections import Counter
from hashlib import sha1
from pathlib import Path
import re
import sys

root=Path(sys.argv[1])
checked=Path(sys.argv[2])
def parse_set(files):
    return {m for p in files for m in re.findall(r'^\[([A-Z0-9_]+)\]\s*$',p.read_text(encoding='utf-8-sig'),re.M)}

def file(path,sha):
    raw=path.read_bytes()
    assert sha1(("blob %s\0"%len(raw)).encode()+raw).hexdigest()==sha, path
    return raw.decode("utf-8-sig")

pbs=root/'PBS'
valid={k:parse_set(pbs.glob(label)) for k,label in [
    ('species','pokemon*.txt'),('ability','abilities*.txt'),('move','moves*.txt'),
    ('type','types*.txt'),('item','items*.txt')]}
assert 'TERAORB' in valid['item']
b=file(root/'Plugins/[DBK_006] Terastallization/[006] Battle.rb',"5d50254d17040116faeeac76a860809cdde16087")
ai=file(root/'Plugins/[DBK_006] Terastallization/[009] Battle_AI.rb',"e6112c733b7dd00123bea06259da3a6e1fa1d443")
assert 'trainer_items.include?(item)' in b and 'has_flag?("TeraOrb")' in b
assert '@trainer.has_skill_flag?("ReserveLastPokemon")' in ai and 'idxPartyEnd - 1' in ai
packs={}
role=None
missing=set()
for line in checked.read_text(encoding='utf-8').splitlines():
    if not line or line.startswith('#'): continue
    if line.startswith('['):
        role,tera,fmt,state=line[1:-1].split()
        assert role not in packs and tera in valid['type'] and fmt==('double' if role=='ryme' else 'single')
        assert state in {'form_unconfirmed','retail_identity_reference'}
        packs[role]=[tera,fmt,state,[]]
        continue
    species,level,ability,moves=line.split('/')
    assert species.split('_')[0] in valid['species'], species
    assert ability in valid['ability'], ability
    for mv in moves.split():
        if mv not in valid['move']: missing.add(mv)
    assert len(set(moves.split()))==len(moves.split()) and len(moves.split()) in [3,4]
    assert len(moves.split())==3 if species in {'BEARTIC','FROSMOTH'} else len(moves.split())==4
    packs[role][3].append((species,int(level),ability,moves))
assert list(packs)==['katy','brassius','iono','kofu','larry','ryme','tulip','grusha','arven','jacq','dendra','geeta']
expected={'arven':(67,68),'geeta':(69,70)}
for role,(tera,fmt,status,party) in packs.items():
    levels=expected.get(role,(65,66))
    assert len(party)==(6 if role in {'arven','dendra','jacq','geeta'} else 5)
    assert [p[1] for p in party]==[levels[0]]*(len(party)-1)+[levels[1]]
    assert any('?' in p[0] for p in party)==(status=='form_unconfirmed')
print('PALDEA_ACADEMY_ACE_RETAIL_REFERENCE_AUDIT_OK roles=%d mons=%d executable=0 unknown_forms=%s missing_pbs_moves=%s' %
 (len(packs),sum(len(entry[3]) for entry in packs.values()),
  sorted(role for role,p in packs.items() if p[2]=='form_unconfirmed'),sorted(missing)))
