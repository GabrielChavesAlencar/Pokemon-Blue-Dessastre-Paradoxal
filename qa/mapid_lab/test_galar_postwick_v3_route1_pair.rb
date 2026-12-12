# G01K two-map fixture with exact pinned Game_Map/Game_Player/MapFactory bodies.
require "json"
require "digest"

class Table
  attr_reader :zsize
  def self._load(x)
    t=new
    rank,w,h,z,n=x.unpack("L<5")
    raise "invalid table" unless [1,3].include?(rank) && w*h*z==n && x.bytesize==20+2*n
    t.instance_variable_set(:@w,w)
    t.instance_variable_set(:@h,h)
    t.instance_variable_set(:@zsize,z)
    t.instance_variable_set(:@v,x.byteslice(20..).unpack("S<*"))
    t
  end
  def [](x,y=0,z=0); @v.fetch(x+y*@w+z*@w*@h); end
end
module RPG
  class Map;end
  class AudioFile;end
  class Tileset;end
end
module GameData
  class TerrainTag
    attr_reader :id
    def self.try_get(num);new(num);end
    def self.get(k);raise unless k==:None;new(0);end
    def initialize(num)
      @id={0=>:None,10=>:TallGrass}.fetch(num)
    end
    def can_surf;false;end
    def waterfall;false;end
    def bridge;false;end
    def ignore_passability;false;end
    def must_walk;@id==:TallGrass;end
    def must_walk_or_run;false;end
    def deep_bush;@id==:TallGrass;end
  end
end
class Probe
  def initialize(map,role)
    @map=map
    @passages=role.instance_variable_get(:@passages)
    @priorities=role.instance_variable_get(:@priorities)
    @terrain_tags=role.instance_variable_get(:@terrain_tags)
  end
  def width; @map.instance_variable_get(:@width);end
  def height; @map.instance_variable_get(:@height);end
  def events; @map.instance_variable_get(:@events);end
  def data; @map.instance_variable_get(:@data);end
end
def check(ok,why);raise why unless ok;end
def read_locked(path,sha)
  raw=File.binread(path)
  check(Digest::SHA1.hexdigest("blob #{raw.bytesize}\0"+raw)==sha,"wrong upstream method provenance")
  raw
end

class Probe
  attr_accessor :map_id
  def update;end
  def refresh;end
end
class PlayerBase
  attr_accessor :x,:y,:direction
  def moving?; false; end
  def jumping?; false; end
  def through; false; end
  def moveto(x,y); @x,@y=x,y;end
  def passable?(*); raise "native edge check unexpectedly went through inside-map stub";end
end
class Game_Player < PlayerBase;end
class Factory
  attr_reader :transitions
  def initialize(maps)
    @maps=maps
    @transitions=[]
  end
  def getMap(id,*); @maps.fetch(id); end
  def getMapNoAdd(id);getMap(id);end
  def getMapIndex(id); @maps.keys.index(id); end
  def setMapChanging(id,map); @transitions<<[:depart,$game_map.map_id,id,map];end
  def setMapChanged(old); @transitions<<[:arrive,old,$game_map.map_id,$game_map];end
  def pbAutoplayOnTransition;end
end
module MapFactoryHelper
  @@MapConnections=nil
  class << self
    attr_accessor :maps,:root
    def load_data(rel)
      raise "unexpected reference-engine path" unless rel=="Data/map_connections.dat"
      Marshal.load(File.binread(File.join(root,rel)))
    end
    def getMapDims(mid)
      map=maps.fetch(mid)
      [map.width,map.height]
    end
  end
end
def bind(klass,raw,names)
  names.each do |name|
    pair=raw.match(/^  def #{Regexp.escape(name)}(?:\(|\r?\n).*?^  end(?=\r?\n)/m)
    check(pair,"pinned engine method missing #{name}")
    klass.class_eval(pair[0],"pinned_engine_methods.rb")
  end
end
def wire(files,header)
  dir=File.join(header,"Data/Scripts/004_Game classes")
  bind(Probe,read_locked(File.join(dir,"004_Game_Map.rb"),"ed9a3244492927e8fdb5e23633671911521b4479"),
       %w[valid? validLax? passable? playerPassable? terrain_tag])
  bind(Game_Player,read_locked(File.join(dir,"008_Game_Player.rb"),"6cb5dbada984a0d96d03d8deb0d0f283375c156f"),%w[passable?])
  source=read_locked(File.join(dir,"005_Game_MapFactory.rb"),"f30f290c14ce92da35c77ee84202d14f127aa8e6")
  bind(Factory,source,%w[getNewMap isPassableFromEdge? isPassable? setCurrentMap])
  helpers=%w[getMapConnections eachConnectionForMap getMapEdge]
  bind(MapFactoryHelper,source,helpers)
  MapFactoryHelper.send(:module_function,*helpers)
  roles=Marshal.load(File.binread(File.join(files,"Data","Tilesets.rxdata")))
  check(roles.size==3 && roles[0].nil?,"unexpected shared tileset catalog")
  maps={}
  [7000,7011].each_with_index do |mid,i|
    raw=Marshal.load(File.binread(File.join(files,"Data","Map#{mid}.rxdata")))
    role=roles[raw.instance_variable_get(:@tileset_id)]
    check(role.equal?(roles[i+1]) && role.instance_variable_get(:@tileset_name)=="QA_Galar_Peer_#{mid}" &&
          raw.instance_variable_get(:@events)=={} && raw.instance_variable_get(:@encounter_list)==[],
          "peer map unexpectedly mounted scripts/events")
    maps[mid]=Probe.new(raw,role)
    maps[mid].map_id=mid
  end
  conn=Marshal.load(File.binread(File.join(files,"Data","map_connections.dat")))
  check(conn==[[7000,"N",32,7011,"S",14]],"native map_connections.dat compass row changed")
  MapFactoryHelper.maps,MapFactoryHelper.root=maps,files
  expected=[[7000,32,0,7011,14,26]]
  grouped=MapFactoryHelper.getMapConnections
  check(grouped[7000]==expected && grouped[7011]==expected,"native connection loader did not normalize the cap");

  maps
end
DIRS={2=>[0,1,8],4=>[-1,0,6],6=>[1,0,4],8=>[0,-1,2]}.freeze
def shortest(mapset,grass,from,to)
  q=[[from,0]]
  seen={from=>true}
  until q.empty?
    (mid,x,y),n=q.shift
    return n if [mid,x,y]==to
    $game_map=at=mapset.fetch(mid)
    DIRS.each do |dir,(dx,dy,reverse)|
      nx,ny=x+dx,y+dy
      next if grass.include?([mid,nx,ny])
      if at.valid?(nx,ny)
        next unless at.passable?(x,y,dir,$game_player) && at.passable?(nx,ny,reverse,$game_player)
        dest=[mid,nx,ny]
      else
        next unless $game_player.passable?(x,y,dir)
        new_map,tx,ty=$map_factory.getNewMap(nx,ny)
        dest=[new_map.map_id,tx,ty]
      end
      next if seen[dest]
      seen[dest]=true
      q<<[dest,n+1]
    end
  end
  raise "peer dry path lost"
end
files,header=ARGV
maps=wire(files,header)
$PokemonGlobal=Struct.new(:bridge,:surfing,:bicycle).new(0,false,false)
$game_screen=Struct.new(:weather_duration).new(0)
$game_player=Game_Player.new
$map_factory=Factory.new(maps)
input=JSON.parse(File.read(File.join(files,"fixture-input.json")))
masks=input["masks"]
locals=0
front=0
open=[]
maps.each_with_index do |(mid,map),i|
  $game_map=map
  map.height.times do |y|
    map.width.times do |x|
      DIRS.each do |d,(dx,dy,rev)|
        bit=1<<((d/2)-1)
        check(map.passable?(x,y,d,$game_player) == ((masks[i][y][x]&bit)==0),"native directed tile #{mid},#{x},#{y}")
        locals+=1
        if !map.valid?(x+dx,y+dy)
          open<<[mid,x,y,d] if $game_player.passable?(x,y,d)
          front+=1
        end
      end
    end
  end
end
check(open==[[7000,32,0,8],[7011,14,25,2]],"an unrelated edge or closed frontier passed")
[[7000,32,-1,8,7011,14,25],[7011,14,26,2,7000,32,0]].each do |a,x,y,f,b,px,py|
  $game_map=maps.fetch(a)
  $game_player.moveto(x,y)
  $game_player.direction=f
  $map_factory.setCurrentMap
  check($game_map.equal?(maps.fetch(b)) && [$game_player.x,$game_player.y]==[px,py],"native factory position differed")
  check($map_factory.transitions.last(2)==[[:depart,a,b,maps[b]],[:arrive,a,b,maps[b]]],"native callback order differed")
end
grass=input.fetch("grass").map { |x,y| [7011,x,y] }
actual=[]
maps.each do |mid,m|
  m.height.times do |y|
    m.width.times { |x| actual<<[mid,x,y] if m.terrain_tag(x,y).id==:TallGrass }
  end
end
check(grass.sort==actual.sort && actual.size==42,"grass tag escaped the committed R01 only")
d=shortest(maps,grass,[7000,42,16],[7011,17,1])
check(d==shortest(maps,grass,[7011,17,1],[7000,42,16]),"asymmetric reachable peer path")
File.write(File.join(files,"engine-peer-receipt.json"),JSON.pretty_generate(
  {schema:"galar-g01k-essentials-paired-method-fixture",single_caps:open,edge_checks:front,
   direction_checks:locals,reciprocal_steps:d,grass_count:42,
   real_game:false,graphics_runtime:false,personal_saves:0,installer:false})+"\n")
puts "MAPID_GALAR_G01K_ESSENTIALS_PEER_METHODS_OK native_maps=2 accepted_edges=2 perimeter_checks=#{front} "
puts "MAPID_GALAR_G01K_TWO_WAY_PATH_OK steps_each_way=#{d} directed_tiles=#{locals} grass=42 game_exe=false installer=false"
