# G01J exercises exact pinned Essentials Game_Map methods on native Marshal.
# RGSS host definitions are a minimal fixture: this does NOT run Game.exe.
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
def new_runtime(files,header)
  raw=read_locked(File.join(header,"Data/Scripts/004_Game classes/004_Game_Map.rb"),
                  "ed9a3244492927e8fdb5e23633671911521b4479")
  terrain=read_locked(File.join(header,"Data/Scripts/010_Data/001_Hardcoded data/011_TerrainTag.rb"),
                      "0ec4c49bfa74a1d26abe1414fde297dbd2ef3349")
  grass=terrain[/GameData::TerrainTag.register\(\{\s*:id\s*=>\s*:TallGrass,.*?\}\)/m]
  check(grass && [/:id_number\s*=>\s*10/,/:deep_bush\s*=>\s*true/,/:must_walk\s*=>\s*true/].all? { |s| grass.match?(s) },
        "runtime terrain fixture no longer reflects exact upstream tag")
  %w[valid? passable? playerPassable? terrain_tag bush? deepBush?].each do |name|
    pair=raw.match(/^  def #{Regexp.escape(name)}\(.*?^  end(?=\r?\n)/m)
    check(pair, "native method unavailable #{name}")
    Probe.class_eval(pair[0], "pinned_game_map.rb")
  end
  map=Marshal.load(File.binread(File.join(files,"Data","Map7011.rxdata")))
  roles=Marshal.load(File.binread(File.join(files,"Data","Tilesets.rxdata")))
  check(roles.size==2 && roles[0].nil? && map.instance_variable_get(:@tileset_id)==1,"not a sealed single-map stage")
  role=roles[1]
  check(role.instance_variable_get(:@tileset_name)=="QA_Galar_R01_V3" &&
        map.instance_variable_get(:@encounter_list).empty? && map.instance_variable_get(:@events).empty?,"unexpected runtime behavior")
  Probe.new(map,role)
end
def travel_len(game,points,a,b)
  todo=[[a,0]]
  seen={a=>true}
  vectors={2=>[0,1,8],4=>[-1,0,6],6=>[1,0,4],8=>[0,-1,2]}
  until todo.empty?
    (x,y),n=todo.shift
    return n if [x,y]==b
    vectors.each do |key,(dx,dy,rev)|
      q=x+dx,y+dy
      next unless points.include?(q) && !seen[q] &&
        game.passable?(x,y,key,$game_player) && game.passable?(*q,rev,$game_player)
      seen[q]=true
      todo.push([q,n+1])
    end
  end
  raise "no dry path for native methods"
end

files,header=ARGV
game=new_runtime(files,header)
$game_player=Object.new
$PokemonGlobal=Struct.new(:bridge,:surfing,:bicycle).new(0,false,false)
input=JSON.parse(File.read(File.join(files,"fixture-input.json")))
masks=input.fetch("sealed_masks")
expected_grass=input.fetch("grass_cells")
ctr=0
seen_grass=[]
check(game.width==30 && game.height==26,"wrong runtime map dimensions")
game.height.times do |y|
  game.width.times do |x|
    [2,4,6,8].zip([1,2,4,8]).each do |dir,bit|
      check(game.passable?(x,y,dir,$game_player) == ((masks[y][x]&bit)==0), "runtime direction mismatch #{x},#{y},#{dir}")
      ctr+=1
    end
    tag=game.terrain_tag(x,y).id
    if expected_grass.include?([x,y])
      check(tag==:TallGrass && game.bush?(x,y) && game.deepBush?(x,y),"lost native grass flags")
      seen_grass << [x,y]
    else
      check(tag==:None && !game.bush?(x,y) && !game.deepBush?(x,y),"grass escaped approved mask")
    end
  end
end
check(seen_grass.sort==expected_grass.sort && seen_grass.size==42,"grass count differs")
seen_grass.each do |x,y|
  $PokemonGlobal.bicycle=true
  check([2,4,6,8].none?{|dir| game.passable?(x,y,dir,$game_player)},"bicycle on TallGrass")
end
$PokemonGlobal.bicycle=false
xp=input.fetch("dry_points")
check(travel_len(game,xp,[14,24],[17,1])==26 && travel_len(game,xp,[17,1],[14,24])==26,"dry path length changed")
check(!game.passable?(14,25,2,$game_player) && !game.passable?(17,0,8,$game_player),"unowned edge opened")
p={schema:"galar-g01j-essentials-method-fixture-v1",directions:ctr,tall_grass:seen_grass.size,
   dry_steps_each_way:26,closed_caps:2,runner:"Ruby with verified Essentials Game_Map movement/grass methods",
   real_game:false,installed:false,personal_saves:0}
File.write(File.join(files,"engine-method-receipt.json"),JSON.pretty_generate(p)+"\n")
puts "MAPID_GALAR_G01J_ESSENTIALS_METHODS_OK directions=#{ctr} grass=#{seen_grass.size} dry_steps_each_way=26 real_game=false installed=false"
