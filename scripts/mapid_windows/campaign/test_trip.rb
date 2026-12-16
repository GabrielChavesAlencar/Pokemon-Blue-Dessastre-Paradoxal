# One continuing world per run. Only engine I/O and battle outcomes are simulated.
module PaldeaTreasureHunt
  module A
    STORE=:@story
    def self.current_state(world); world.instance_variable_get(STORE); end
  end
  module F
    def self.owner?(map,actor,id,name)
      map.events[id].equal?(actor) && actor.name==name
    end
  end
  def self.announced?(world); A.current_state(world)[:announced]; end
end
def pbMessage(*); 0; end
def pbConfirmMessage(*); true; end
# INSERT_STORY
module GameData
  module Item
    def self.exists?(key); key==:EXPCHARM; end
  end
end
class TestBag
  def initialize; @items=[]; end
  def has?(item); @items.include?(item); end
  def add(item); raise "duplicate #{item}" if has?(item); @items<<item; true; end
  def remove(item); !!@items.delete(item); end
end
Hero=Struct.new(:x,:y)
Event=Struct.new(:name,:x,:y)
Place=Struct.new(:map_id,:events)
Trainer=Struct.new(:party,:money) do
  def heal_party; true; end
end
Monster=Struct.new(:able?)
Temp=Struct.new(:in_battle,:player_transferring)
Gate=PaldeaExpansionGate
Study=PaldeaMossuiStudy
Ending=PaldeaKitakamiEnding
Masks=PaldeaKitakamiMasks
[Study,PaldeaKitakamiFestival,PaldeaKitakamiCrystal,PaldeaKitakamiRevival].each do |provider|
  provider.define_singleton_method(provider==Study ? :register_item : :register) { true }
end
Masks.define_singleton_method(:mask_id) { |kind| Masks::STOCK.fetch(kind) }
[[PaldeaMossuiRuntime,:battle],[PaldeaKitakamiSigns,:trainer_battle],
 [PaldeaKitakamiCrystal,:battle],[Masks,:battle],[Ending,:battle_mask]].each do |provider,key|
  provider.define_singleton_method(key) do |*args,**_kw|
    raise "profile #{args.inspect}" unless args.include?($profile)
    $fights+=1
    1
  end
end
Ending.define_singleton_method(:capture) do |profile|
  raise "capture" if $caught || profile!=$profile
  $caught=true
  123456
end

POSITIONS={}
[BLUE_PALDEA_KITAKAMI_SIGNS,BLUE_PALDEA_KITAKAMI_DEN,BLUE_PALDEA_KITAKAMI_FESTIVAL,
 BLUE_PALDEA_KITAKAMI_FINAL_SIGN,BLUE_PALDEA_KITAKAMI_CRYSTAL,BLUE_PALDEA_KITAKAMI_REVIVAL,
 BLUE_PALDEA_KITAKAMI_MASKS,BLUE_PALDEA_KITAKAMI_ENDING].each do |table|
  table.each_value { |mid,pos,name| POSITIONS[[mid,name]]=pos }
end
PaldeaKitakamiVisit::LOCATIONS.each_value { |mid,name,pos| POSITIONS[[mid,name]]=pos }
PaldeaMossuiRuntime::DOORS.each_value { |pos,name| POSITIONS[[8063,name]]=pos }
POSITIONS[[8063,PaldeaMossuiOpening::CARMINE]]=PaldeaMossuiOpening::STANCE

# INSERT_EVENTS
def interact(mid,id,travel=true)
  raise "wrong map #{$here} expected #{mid}" unless $here==mid
  label,x,y,provider,command,arg,warp=EVENTS.fetch([mid,id])
  pos=POSITIONS.fetch([mid,label])
  raise "not adjacent #{mid}/#{id}" unless (pos[0]-x).abs+(pos[1]-y).abs==1
  puts "STEP #{mid} #{id} #{pos.join(' ')} #{travel ? 1 : 0}"
  $game_map=Place.new(mid,{id=>Event.new(label,x,y)})
  $game_player=Hero.new(*pos)
  args=[id,$game_map.events[id]]
  args<<arg if arg
  outcome=provider.public_send(command,*args)
  if warp
    raise "unexpected gate #{mid}/#{id} #{outcome.inspect}" unless !!outcome==travel
    $here=warp[0] if travel
  elsif [:wrong_owner,:locked,:unfinished,:missing,:no_space,:unavailable,:need_party,:wrong_anchor].include?(outcome)
    raise "rejected #{mid}/#{id}: #{outcome}"
  end
  $used[[mid,id]]=true
  $steps+=1
  outcome
end

def route(*legs)
  legs.each do |ids|
    local=$here
    ids.each { |id| interact(local,id) }
  end
end

[:before,:after].each do |profile|
  $profile=profile
  $fights=$steps=0
  $used={}
  $caught=false
  $PokemonGlobal=Object.new
  $PokemonGlobal.instance_variable_set(Gate::A::STORE,{foreign:32,announced:true,Gate::BASE_ENDING=>profile==:after}.freeze)
  $player=Trainer.new([Monster.new(true)],0)
  $bag=TestBag.new
  $game_temp=Temp.new(false,false)
  $here=8031
  route([14])
  interact(8064,1,false)
  route([2],[2,5],[4,4,4,6],[3])
  interact(8063,8,false)
  route([7],[2],[2,1],[1],[8],[2],[2,3],[2,3],[2,1],[1],[1],[1])
  route([9,10,8],[2],[4,5,6,7,8,4,9,1],[1],[9,3,7],[3],[2],[2,3,1],[1],[1])
  route([5],[4,6],[9,8],[2],[3],[4],[2,3,1],[1],[1],[1],[9,7],[2],[3,4,1],[1])
  route([8],[2],[10,3],[5,3],[3,1],[1],[1],[1],[11,12,13,8],[2],[3],[3],[3,1])
  route([6,7,1],[1],[1],[7],[3],[3,2],[4,1],[1],[1])
  $PokemonGlobal,$bag=Marshal.load(Marshal.dump([$PokemonGlobal,$bag]))
  route([14,8],[2],[3],[8,3],[3,1],[1],[1],[1],[7],[2],[5,1],[1],[5])
  raise "early credits" if Gate.kitakami_ending?($PokemonGlobal)
  route([4,6],[1],[1])
  raise "no return or ending" unless $here==8031 && Gate.kitakami_ending?($PokemonGlobal)
  raise "wrong profile" unless Gate.blueberry_story?($PokemonGlobal)==(profile==:after)
  raise "missing catch" unless $caught && Ending.state($PokemonGlobal)[:personal_id]==123456
  raise "unrelated state" unless Gate::A.current_state($PokemonGlobal)[:foreign]==32
  raise "missing actors #{EVENTS.keys-$used.keys}" unless EVENTS.keys.sort==$used.keys.sort
  puts "KITAKAMI_CHAIN_OK #{profile} #{$steps} #{$used.length} #{$fights}"
end
