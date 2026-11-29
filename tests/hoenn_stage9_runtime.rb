# Stage09 Ruby scenario simulation. No Game.exe, donor ZIP or real saves.
class H9Global;attr_accessor :blue_regions,:partner;end
class H9Player
  attr_accessor :party,:gender
  attr_reader :heals
  def initialize;@party=[:TREECKO,:RALTS];@gender=0;@heals=0;end
  def heal_party;@heals+=1;end
end
class H9Bag
  attr_accessor :can_add
  attr_reader :items
  def initialize;@items=Hash.new(0);@can_add=true;end
  def has?(key);@items[key]>0;end
  def add(key,n=1);return false unless @can_add;@items[key]+=n;true;end
  def remove(key,n=1);return false if @items[key]<n;@items[key]-=n;true;end
end
module GameData
  module Item
    Row=Struct.new(:move)
    @data={MAGMAEMBLEM:nil,TM04: :CALMMIND,HM08: :WATERFALL,HM06: :DIVE,SUPERROD:nil}
    def self.exists?(id);@data.key?(id);end
    def self.get(id);Row.new(@data.fetch(id));end
  end
end
module BlueRegions
  def self.local_achievements(state,area)
    state.fetch("achievements",{}).fetch(area,[])
  end
  def self.award(state,area,badge)
    return false unless area=="HOENN"&&badge=="MIND"&&
                        state["initial"]=="HOENN"&&state["current"]=="HOENN"
    list=(state["achievements"]["HOENN"]||=[])
    return false if list.include?(badge)
    list<<badge
    true
  end
end
module BlueRegionStart;def self.select_and_prepare;false;end;end
module EventHandlers;def self.add(*args);true;end;end
module TrainerBattle
  @calls=[]
  @partners=[]
  class << self
    attr_accessor :result
    attr_reader :calls, :partners
    def start(*args)
      @calls << args
      @partners << $PokemonGlobal.partner
      @result != false
    end
  end
end
class H9Map
  attr_accessor :map_id, :events
  def initialize
    @map_id = 780
    @events = {}
  end
  def valid?(x, y); x.between?(0, 79) && y.between?(0, 79); end
end
H9Event = Struct.new(:id, :name) do
  def refresh; end
end
class H9Avatar
  attr_accessor :x,:y,:direction
  def initialize;@x,@y,@direction=16,19,2;end
  def moveto(x,y);@x,@y=x,y;end
end
module BlueRegionTravel
  @calls=[]
  class << self
    attr_accessor :failure
    attr_reader :calls
    def move_to(point)
      raise "transferencia simulada falhou" if @failure
      @calls<<point
      $game_map.map_id=point[0]
      $game_player.moveto(point[1],point[2])
      $game_player.direction=point[3]
      true
    end
  end
end
$messages=[]
$rules=[]
$allow_double=true
$menu_choice=0
$allow_confirm=true
def _INTL(s,*args)
  args.each_with_index{|a,i|s=s.gsub("{#{i+1}}",a.to_s)}
  s
end
def pbMessage(s,*args);$messages<<s;args.first.is_a?(Array) ? $menu_choice : 0;end
def pbConfirmMessage(s);$messages<<s;$allow_confirm;end
def pbFadeOutIn;yield;end
def setBattleRule(s);$rules<<s;end
def pbCanDoubleBattle?;$allow_double;end
def pbRegisterPartner(type,name,version)
  $PokemonGlobal.partner = [type,name,version]
end
def assert9(ok,msg);raise "[HOENN_STAGE9] #{msg}" unless ok;end

require File.expand_path(ARGV.fetch(0))
class H9Factory
  prepend BlueHoennPilot::StoryBorderGates
  attr_accessor :destination
  def getNewMap(*)
    [Struct.new(:map_id).new(destination), 0, 0]
  end
  def isPassableFromEdge?(*); true; end
end
BlueHoennPilot.define_singleton_method(:metadata) do
  [[708,25,6],{
    33=>733,39=>739,69=>769,76=>876,79=>879,81=>881,82=>882,
    141=>941,144=>844,146=>846,148=>848,180=>780,182=>782,206=>906,215=>815,
    216=>816,217=>817,213=>913
  }]
end
$PokemonGlobal=H9Global.new
$PokemonGlobal.blue_regions={"current"=>"DECADES"}
$player=H9Player.new
$bag=H9Bag.new
$game_map=H9Map.new
$game_player=H9Avatar.new
$game_self_switches={}
$scene=Object.new

initial=Marshal.dump($PokemonGlobal.blue_regions)
assert9(!BlueHoennPilot.pyre_orb_scene,"Mt Pyre flag leaked into Decades")
assert9(!BlueHoennPilot.pyre_aqua_grunt(920),"Aqua leaked into Decades")
assert9(!BlueHoennPilot.enter_magma_hideout,"Magma leaked into Decades")
assert9(!BlueHoennPilot.tate_liza,"Mind badge leaked into Decades")
assert9(!BlueHoennPilot.steven_house_stage9,"Dive leaked into Decades")
assert9(Marshal.dump($PokemonGlobal.blue_regions)==initial,"Decades state changed")

$PokemonGlobal.blue_regions={
  "version"=>1,"initial"=>"HOENN","current"=>"HOENN",
  "achievements"=>{"HOENN"=>["STONE","KNUCKLE","DYNAMO","HEAT","BALANCE","FEATHER"]},
  "hoenn_pilot"=>{"starter"=>"TREECKO","stern_delivery_ready"=>true,
                   "museum_fee_paid"=>true,"museum_aqua_1_defeated"=>true,
                   "museum_aqua_2_defeated"=>true,"stern_package_delivered"=>true}
}
flags=BlueHoennPilot.state
factory = H9Factory.new
$game_map.map_id = 769
factory.destination = 844
assert9(!BlueHoennPilot.enter_aqua_hideout, "Hideout opened before the theft")
assert9(!factory.isPassableFromEdge?(80, 20), "Route 124 opened before the theft")
factory.destination = 941
assert9(factory.isPassableFromEdge?(-1, 20), "The Aqua patrol closed an unrelated edge")
$game_map.map_id = 817
assert9(BlueHoennPilot.stage9_transfer(217, 216, 22, 18), "Legacy Aqua save cannot return between floors")
assert9(BlueHoennPilot.stage9_transfer(216, 69, 70, 6), "Legacy Aqua save cannot retreat to Lilycove")
$game_map.map_id = 780
assert9(!BlueHoennPilot.mind_badge?,"Mind already earned")
assert9(!BlueHoennPilot.pyre_orb_scene,"Pyre orb stolen before grunts")
assert9(!BlueHoennPilot.enter_magma_hideout,"Magma opened without emblem")
TrainerBattle.result=false
assert9(!BlueHoennPilot.pyre_aqua_grunt(920),"Aqua loss granted victory")
assert9(!flags["pyre_aqua_920_defeated"],"Aqua flag set on loss")
TrainerBattle.result=true
for ver in [920,921,922,923]
  assert9(BlueHoennPilot.pyre_aqua_grunt(ver),"Pyre grunt #{ver} didn't complete")
  assert9(!BlueHoennPilot.pyre_aqua_grunt(ver),"Pyre grunt #{ver} repeated")
end
assert9(BlueHoennPilot.pyre_orb_scene,"Orb event failed")
assert9(flags["pyre_orb_stolen"],"Red Orb story flag missing")
assert9(!BlueHoennPilot.pyre_orb_scene,"Orb event duplicated")
$bag.can_add=false
assert9(!BlueHoennPilot.pyre_elder,"Magma Emblem with full bag")
assert9(!flags["magma_emblem_received"],"Emblem flag on failed gift")
$bag.can_add=true
assert9(BlueHoennPilot.pyre_elder,"Magma Emblem not delivered")
assert9($bag.items[:MAGMAEMBLEM]==1,"Emblem missing")
assert9(BlueHoennPilot.pyre_elder,"Elder repeat talk failed")
assert9($bag.items[:MAGMAEMBLEM]==1,"Emblem duplicated")

$game_map.map_id=780
assert9(BlueHoennPilot.enter_magma_hideout,"Magma entrance did not open")
assert9($game_map.map_id==782,"Magma entered wrong map")
BlueRegionTravel.failure=true
previous=[$game_map.map_id,$game_player.x,$game_player.y]
assert9(!BlueHoennPilot.stage9_transfer(182,206,16,20),"Failed transfer returned success")
assert9(previous==[$game_map.map_id,$game_player.x,$game_player.y],
        "Failed transfer changed player location")
BlueRegionTravel.failure=false
TrainerBattle.result=false
assert9(!BlueHoennPilot.magma_hideout_grunt(940),"Magma loss counted as win")
TrainerBattle.result=true
for ver in [940,941]
  assert9(BlueHoennPilot.magma_hideout_grunt(ver),"Magma grunt #{ver} didn't complete")
end
TrainerBattle.result=false
assert9(!BlueHoennPilot.magma_hideout_tabitha,"Tabitha loss counted as victory")
assert9(!flags["hideout_tabitha_defeated"],"Tabitha saved after loss")
TrainerBattle.result=true
assert9(BlueHoennPilot.magma_hideout_tabitha,"Tabitha victory failed")
TrainerBattle.result=false
assert9(!BlueHoennPilot.magma_hideout_maxie,"Maxie loss counted as victory")
TrainerBattle.result=true
assert9(BlueHoennPilot.magma_hideout_maxie,"Maxie victory failed")
assert9(BlueHoennPilot.groudon_hideout,"Groudon did not awaken")
assert9(flags["groudon_awakened"],"Groudon story milestone missing")
assert9(!BlueHoennPilot.groudon_hideout,"Groudon event replayed")
assert9(!flags["slateport_submarine_stolen"],"Submarine stolen too early")
$game_map.map_id=739
assert9(BlueHoennPilot.stern && $messages.last.include?("Operações do porto"),
        "Stern did not direct the player to the harbor")
assert9(!BlueHoennPilot.slateport_submarine_news && !flags["slateport_submarine_stolen"],
        "The museum bypassed the harbor")
$game_map.map_id=733
$menu_choice=2
flags["stern_package_delivered"]=false
assert9(BlueHoennPilot.slateport_harbor && !flags["slateport_submarine_stolen"],
        "The submarine scene skipped the Devon delivery")
flags["stern_package_delivered"]=true
$allow_confirm=false
assert9(!BlueHoennPilot.slateport_harbor && !flags["slateport_submarine_stolen"],
        "Cancelling the scene unlocked the Aqua hideout")
$allow_confirm=true
assert9(BlueHoennPilot.slateport_harbor,"The harbor scene did not register submarine theft")
assert9(flags["slateport_submarine_stolen"],"Submarine theft missing")
assert9(!BlueHoennPilot.slateport_submarine_news,"The submarine scene played twice")
assert9(BlueHoennPilot.slateport_harbor && $messages.last.include?("isolada"),
        "Harbor operations status did not reflect the theft")
$menu_choice=0
$game_map.map_id=739
assert9(BlueHoennPilot.stern,"Stern repeat dialogue failed")

$game_map.map_id=769
factory.destination = 844
assert9(!factory.isPassableFromEdge?(80, 20), "Route 124 opened before the submarine escaped")
factory.destination = 876
[844, 846, 848].each do |map_id|
  $game_map.map_id = map_id
  assert9(!factory.isPassableFromEdge?(80, 45), "Mossdeep opened from coast map #{map_id}")
end
$game_map.map_id = 876
factory.destination = 844
assert9(factory.isPassableFromEdge?(-1, 20), "A legacy save cannot leave Mossdeep")
$game_map.map_id = 769
assert9(BlueHoennPilot.enter_aqua_hideout,"Aqua entrance failed")
assert9(BlueRegionTravel.calls.last == [815, 14, 29, 2], "Wrong Aqua entrance point")
assert9(!BlueHoennPilot.aqua_hideout_grunt(950), "An Aqua grunt battle started on another floor")
$game_map.map_id = 816
$game_map.events = {1 => H9Event.new(1, "HN9_Grunt_950")}
TrainerBattle.result=false
assert9(!BlueHoennPilot.aqua_hideout_grunt(950),"Aqua grunt loss counted as victory")
assert9(!$game_self_switches[[816, 1, "A"]], "Aqua grunt vanished on defeat")
TrainerBattle.result=true
[950, 951, 952].each do |ver|
  assert9(BlueHoennPilot.aqua_hideout_grunt(ver),"Aqua hideout grunt #{ver} failed")
end
assert9($game_self_switches[[816, 1, "A"]], "Defeated Aqua grunt was not retired")
assert9(!BlueHoennPilot.aqua_hideout_grunt(950), "Aqua grunt victory can be repeated")
$game_map.map_id = 817
$game_map.events = {1 => H9Event.new(1, "HN9_Story_Submarine"), 2 => H9Event.new(2, "HN13_ArchieDock")}
assert9(BlueHoennPilot.aqua_hideout_grunt(953), "First dock grunt battle failed")
battles = TrainerBattle.calls.length
assert9(!BlueHoennPilot.aqua_hideout_matt && TrainerBattle.calls.length == battles, "Matt ignored the last grunt")
assert9(!BlueHoennPilot.submarine_escape && !flags["submarine_escaped"], "Submarine bypassed Matt")
assert9(BlueHoennPilot.aqua_hideout_grunt(954), "Last dock grunt battle failed")
TrainerBattle.result=false
assert9(!BlueHoennPilot.aqua_hideout_matt,"Matt loss counted as win")
assert9(!flags["aqua_matt_defeated"],"Matt flag on loss")
TrainerBattle.result=true
assert9(BlueHoennPilot.aqua_hideout_matt,"Matt battle failed")
assert9(!flags["submarine_escaped"], "Matt victory skipped the dock scene")
assert9(BlueHoennPilot.aqua_dock_archie,"Submarine escape event failed")
assert9(flags["submarine_escaped"],"Submarine not escaped")
assert9(!BlueHoennPilot.submarine_escape,"Submarine duplicated")
assert9($game_self_switches[[817, 1, "A"]] && $game_self_switches[[817, 2, "A"]],
        "Submarine scene stayed visible after escape")
$game_self_switches.clear
BlueHoennPilot.refresh_aqua_hideout
assert9($game_self_switches[[817, 1, "A"]] && $game_self_switches[[817, 2, "A"]],
        "A loaded Aqua bay did not restore completed event pages")
$game_map.map_id = 769
factory.destination = 844
assert9(factory.isPassableFromEdge?(80, 20), "Route 124 stayed closed after the escape")
$game_map.map_id = 844
factory.destination = 876
assert9(factory.isPassableFromEdge?(80, 45), "Mossdeep stayed closed after the escape")
assert9(!BlueHoennPilot.space_center_steven,"Space invasion skipped before Mind")

$game_map.map_id=882
$allow_double=true
assert9(!BlueHoennPilot.mossdeep_gym_leaders,"Leaders started before the circuit")
assert9(!BlueHoennPilot.mossdeep_switch(:B),"Switch B worked without power from A")
assert9(!BlueHoennPilot.mossdeep_panel(:A,23,28),"Panel A worked without its switch")
assert9(BlueHoennPilot.mossdeep_switch(:A),"Switch A failed")
assert9(BlueHoennPilot.mossdeep_panel(:A,23,28),"Powered Panel A failed")
assert9(!BlueHoennPilot.mossdeep_panel(:B,24,13),"Panel B worked without its switch")
assert9(BlueHoennPilot.mossdeep_switch(:B),"Switch B failed")
assert9(BlueHoennPilot.mossdeep_panel(:B,24,13),"Powered Panel B failed")
$allow_double=false
assert9(!BlueHoennPilot.tate_liza,"Twin leaders bypassed double battle requirement")
$allow_double=true
TrainerBattle.result=false
assert9(!BlueHoennPilot.tate_liza,"Tate/Liza loss counted as badge")
assert9(!BlueHoennPilot.mind_badge?,"Mind granted on loss")
$bag.can_add=false
TrainerBattle.result=true
assert9(BlueHoennPilot.tate_liza,"Tate/Liza victory failed")
assert9(BlueHoennPilot.mind_badge?,"Mind badge missing")
assert9($rules.include?("double"),"Twin battle wasn't designated double")
assert9(!flags["tate_liza_tm_given"],"TM granted with full bag")
$bag.can_add=true
assert9(BlueHoennPilot.tate_liza,"Delayed Calm Mind not delivered")
assert9($bag.items[:TM04]==1,"Calm Mind TM missing")
assert9(!BlueHoennPilot.tate_liza,"Calm Mind duplicate")
assert9(TrainerBattle.calls.count([:BLUE_HOENN_TATE_LIZA,"Tate & Liza",982])==2,
       "Tate/Liza battle repeated after win")
$game_map.map_id=881
assert9(!BlueHoennPilot.space_access,"Space floor opened before the grunts")
TrainerBattle.result=false
assert9(!BlueHoennPilot.space_magma_grunt(991),"Space grunt loss counted as win")
TrainerBattle.result=true
for ver in [991,994]
  assert9(BlueHoennPilot.space_magma_grunt(ver),"Space grunt #{ver} failed")
end
assert9(BlueHoennPilot.space_access,"Space floor stayed closed after both grunts")
prior=[:LASS,"Outro parceiro",3]
$PokemonGlobal.partner=prior
$allow_confirm=false
assert9(!BlueHoennPilot.space_center_steven && $PokemonGlobal.partner.equal?(prior),
       "Canceled Space battle changed partner or progressed")
$allow_confirm=true
TrainerBattle.result=false
assert9(!BlueHoennPilot.space_center_steven,"Space battle loss counted as win")
assert9(!flags["space_center_saved"],"Space was saved despite loss")
assert9($PokemonGlobal.partner.equal?(prior),"Space loss forgot the previous partner")
TrainerBattle.result=true
assert9(BlueHoennPilot.space_center_steven,"Space Magma double battle failed")
assert9(TrainerBattle.calls.last==[:BLUE_HOENN_TABITHA,"Tabitha",993,:BLUE_HOENN_MAXIE,"Maxie",992],
       "Space bosses were not sent to one battle")
assert9(TrainerBattle.partners.last==[:BLUE_HOENN_CHAMPION,"Steven",1301] &&
        $PokemonGlobal.partner.equal?(prior),"Space battle did not use and restore its partner")
assert9(flags["space_center_saved"],"Space mission flag missing")
assert9(BlueHoennPilot.space_center_steven,"Steven post-battle talk missing")

$bag.can_add=false
assert9(!BlueHoennPilot.steven_house_stage9,"Dive granted with full bag")
assert9(!flags["hm_dive_received"],"Dive flag set despite no gift")
$bag.can_add=true
assert9(BlueHoennPilot.steven_house_stage9,"Dive not delivered")
assert9($bag.items[:HM06]==1 && $bag.items[:HM08]==0,"Wrong item for Dive")
assert9(!BlueHoennPilot.steven_house_stage9,"Dive duplicated")
assert9(BlueHoennPilot.super_rod_stage9,"Super Rod gift failed")
assert9(!BlueHoennPilot.super_rod_stage9,"Super Rod duplicated")

$PokemonGlobal.blue_regions=Marshal.load(Marshal.dump($PokemonGlobal.blue_regions))
assert9(BlueHoennPilot.mind_badge?,"Mind lost after save/reload")
assert9(!BlueHoennPilot.tate_liza,"Tate/Liza repeated after reload")
assert9(!BlueHoennPilot.submarine_escape,"Submarine repeated after reload")
assert9($bag.items[:HM06]==1&&$bag.items[:TM04]==1,"Dive/TM duplicated")
$PokemonGlobal.blue_regions["current"]="JOHTO"
before=Marshal.dump($PokemonGlobal.blue_regions)
assert9(!BlueHoennPilot.pyre_elder,"Pyre leaked to Johto")
assert9(!BlueHoennPilot.tate_liza,"Tate/Liza leaked to Johto")
assert9(!BlueHoennPilot.space_center_steven,"Steven leaked to Johto")
assert9(Marshal.dump($PokemonGlobal.blue_regions)==before,"Johto save changed")
puts "HOENN_STAGE9_RUNTIME_OK"
