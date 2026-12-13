require_relative "../scripts/regions/GalarWedgehurstChapter"
module EventHandlers
  def self.add(*);end
end
class Scene_Map
  def transfer_player;end
end
class PokemonMapFactory
  def setCurrentMap;end
end
class TestMap
  attr_accessor :map_id
  attr_reader :width,:height,:events
  def initialize(id,w,h)
    @map_id,@width,@height=id,w,h
    @events={}
  end
  def valid?(x,y);x>=0&&y>=0&&x<width&&y<height;end
end
class TestInterpreter
  def initialize(e); @event=e;@list=e.list;end
  def running?;true;end
  def get_self;@event;end
end
def ck(x); raise "native Wedgehurst transit contract failed" unless x;end
m=BlueGalarWedgehurstChapter
ck(!m.install_native_observers!)
c=m.const_get(:Contract).allocate
class << c
  attr_accessor :fake_stage
  def current;{step:@fake_stage}.freeze;end
  def bump(_,step); @fake_stage=step; end
end
c.fake_stage=0
m.instance_variable_set(:@contract,c)
ck(m.install_native_observers!&&m.install_native_observers!)
r=TestMap.new(7011,30,26)
town=TestMap.new(7001,56,47)
lab=TestMap.new(7024,30,18)
c.instance_variable_set(:@maps,{r01:{id:7011,size:[30,26],sha256:"a"},town:{id:7001,size:[56,47],sha256:"b"},
  lab:{id:7024,size:[30,18],sha256:"c"}})
signed={r01:r,town:town,lab:lab}
c.instance_variable_set(:@attest_map,->(obj,key,_){signed[key].equal?(obj)})
e=Struct.new(:name,:map_id,:trigger,:x,:y,:list).new("GALAR_G01I_TO_LAB",7001,0,45,35,[])
town.events[7241]=e
c.instance_variable_set(:@edges,{
  from_route1:{depart:[17,-1],arrive:[16,46],facing:8,contact:nil},
  back_route1:{depart:[16,47],arrive:[17,0],facing:2,contact:nil},
  to_lab:{depart:[45,36],arrive:[14,16],facing:8,contact:{id:7241,xy:[45,35],approach:[45,36],facing:8}},
  from_lab:{depart:[14,16],arrive:[45,36],facing:2,contact:nil}
})
$player=Object.new
$PokemonGlobal=Object.new
$game_player=Struct.new(:x,:y,:direction) do
  def moving?;false;end
end.new(17,0,8)
$scene=Scene_Map.new
$map_factory=PokemonMapFactory.new
$game_map=r
ck(!c.enter_native_border_frame!($map_factory))
$game_player.y=-1
f=c.enter_native_border_frame!($map_factory)
ck(f&&!c.observe_stock_border_target!(7024,town,$map_factory)&&c.observe_stock_border_target!(7001,town,$map_factory))
$game_map=town
$game_player.x=16
$game_player.y=46
ck(c.finish_native_border_frame!(f,$map_factory)&&c.fake_stage==1&&c.cancel_native_border_frame!(f))
ck(!c.finish_native_border_frame!(f,$map_factory))
$game_player.x=45
$game_player.y=36
i=TestInterpreter.new(e)
$game_system=Struct.new(:map_interpreter).new(i)
$game_temp=Struct.new(:in_battle,:player_transferring,:message_window_showing,:transition_processing).
  new(false,false,false,false)
ck(c.authorize_native_door!(:to_lab,i))
ck(!c.enter_native_door_frame!([7024,14,15,8],$scene,$map_factory))
ck(c.authorize_native_door!(:to_lab,i))
door=c.enter_native_door_frame!([7024,14,16,8],$scene,$map_factory)
ck(door)
lab.map_id=0
ck(c.observe_uninitialized_door_map!(7024,lab,$scene,$map_factory))
lab.map_id=7024
$game_map=lab
$game_player.x=14
$game_player.y=16
ck(c.finish_native_door_frame!(door,$scene,$map_factory)&&c.fake_stage==2)
ck(!c.finish_native_door_frame!(door,$scene,$map_factory))
puts "MAPID_GALAR_G01B_WEDGEHURST_STOCK_TRANSITS_SOURCE_OK edge=true command201=true native=false"
