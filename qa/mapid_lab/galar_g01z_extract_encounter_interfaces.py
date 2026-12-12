"""Only patch copies for a detached, exact-source headless proof.

Pinned stock Decades methods retain actual ordinary Journey and native method
interfaces. Patching is never offered as an installer/game operation.
"""
from hashlib import sha1
from pathlib import Path
import re,sys,zlib
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from scripts.official_rules.prepare_restore import Marshal

STOCK="0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35"
JOURNEY="9807278dab71bfeffbf07966573531fef64628b5"
Y_HEAD="c1b064022eda1279072feba06abc255a09dd02ed"

def blob(data): return sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()

def method(src,heading,sp):
    heading=" "*sp+heading
    end=" "*sp+"end"
    found=re.findall(r"^"+re.escape(heading)+r"\n[\s\S]*?^"+end+r"$",src,re.M)
    if len(found)!=1:raise ValueError(heading)
    return found[0]+"\n"

def extract(archive,journey,engine_out,journey_out):
    data=archive.read_bytes(); overlay=journey.read_bytes()
    if blob(data)!=STOCK or blob(overlay)!=JOURNEY:
        raise ValueError("wrong pinned production source")
    if engine_out.exists() or journey_out.exists():raise ValueError("never overwrite original input or output")
    parts={name.decode():zlib.decompress(payload).decode().replace("\r\n","\n")
          for _,name,payload in Marshal(data).read() if name}
    gen=method(parts["Overworld_WildEncounters"],"def pbGenerateWildPokemon(species, level, isRoamer = false)",0)
    battle=method(parts["Battle"],"def initialize(scene, p1, p2, player, opponent)",2)
    foes=method(
        parts["Overworld_BattleStarting"].split("class TrainerBattle",1)[0],"def self.generate_foes(*args)",2)
    if (':on_wild_pokemon_created' not in gen or 'ScaleWildEncounterLevels' not in parts["Overworld_EncounterModifiers"] or
        '@party2            = p2' not in battle or 'ret.push(pkmn)' not in foes or
        'WildBattle.start(encounter, can_override: true)' not in parts["Overworld"] or
        'pbGenerateWildPokemon(species, arg[1])' not in foes):
        raise ValueError("native hook body changed")
    text=overlay.decode()
    base_g="    def pbGenerateWildPokemon(species,level,isRoamer=false)\n"
    base_i="    def initialize(*args)\n      authored_weald="
    if text.count(base_g)!=1 or text.count(base_i)!=1:raise ValueError("Journey anchors changed")
    text=text.replace(base_g,base_g+'''      scope=BlueGalarRoute01EncounterScope.active if BlueCampaign.active?
      if scope && (ticket=scope.begin_generator(species,level,isRoamer))
        return scope.end_generator(ticket,super(species,level,isRoamer))
      end
''')
    text=text.replace(base_i,'''    def initialize(*args)
      scope=BlueGalarRoute01EncounterScope.active if BlueCampaign.active?
      if scope && (ticket=scope.begin_initializer(args[2],args[4]))
        result=super(*args)
        scope.end_initializer(ticket,self)
        return result
      end
      authored_weald=''')
    with engine_out.open("x",encoding="utf8") as f:
        f.write(gen+"\nclass Battle\n"+battle+"end\n\nclass WildBattle\n"+foes+"end\n")
    with journey_out.open("x",encoding="utf8") as f:
        f.write(text)
    print("MAPID_GALAR_G01Z_STOCK_JOURNEY_SPLICE_OK native_blob="+STOCK+" journey_blob="+JOURNEY)

if __name__=="__main__":
    if len(sys.argv)!=5:raise SystemExit("usage: galar_g01z_extract_encounter_interfaces.py PINNED_NATIVE PINNED_JOURNEY ENGINE_OUT JOURNEY_COPY_OUT")
    extract(*map(Path,sys.argv[1:]))
