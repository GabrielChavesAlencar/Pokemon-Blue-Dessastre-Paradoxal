# INACTIVE VNext overlay. Preserves exact original Map7147 and Role7147 bytes.
# Explicit bind after signed G6 loader, only authorized disposable native QA.
module MapIDGalarBayBeachNativeOverlay
  extend self
  D={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  def data;MapIDGalarBayBeachData;end
  def ready?;@ready==true;end
  def bind!
    return true if ready?
    raise "G6 geometry prerequisite" unless MapIDGalarG6Native.ready?
    mid=data::MAP_ID;row=MapIDGalarG6NativeData::MAPS.fetch(mid)
    raise "Bay native role mismatch" unless row["role"]==data::ROLE_ID && [row["w"],row["h"]]==[data::W,data::H]
    path="Data/blue-galar-complete-geometry/Map#{mid}.rxdata";rp="Data/blue-galar-complete-geometry/Role#{mid}.rxdata"
    crypto=BlueMapIDKalosStartSeal.crypto
    raise "Bay body/role source SHA mismatch" unless File.file?(path)&&File.file?(rp)&&crypto.sha256(File.binread(path))==data::BODY_SHA&&crypto.sha256(File.binread(rp))==data::ROLE_SHA
    raw=Marshal.load(File.binread(path));rr=Marshal.load(File.binread(rp))
    raise "Bay native body/role format" unless raw.is_a?(RPG::Map)&&[raw.width,raw.height,raw.tileset_id]==[data::W,data::H,1]&&rr.is_a?(Array)&&rr[1].is_a?(RPG::Tileset)
    role=rr[1];@signatures={}
    cells=data::CELLS
    raise "Bay signed candidate membership" unless cells.size==225&&cells.uniq.size==225&&cells.all?{|xy|MapIDGalarBayBeachGate.new_dry_tile?(mid,*xy)}&&!cells.include?(data::TREE)
    base=MapIDGalarG6NativeData::MASKS.fetch(mid)
    raise "Bay source dry overlap" unless (cells & (base["walk"]+base["water"]+base["hazard"])).empty?
    cells.each do |xy|
      x,y=xy;ids=[0,1,2].map{|z|raw.data[x,y,z]}
      raise "Bay source dry role #{xy}" unless check_signature(role,ids)
      @signatures[xy.freeze]=ids.freeze
    end
    @base_walk=base["walk"].each_with_object({}){|xy,h|h[xy.freeze]=true}
    @base_water=base["water"].each_with_object({}){|xy,h|h[xy.freeze]=true}
    # No body/role mutation. Movement wrapper consumes signed blocked-dry tile
    # proof on every candidate transition, including both old-dry adjacencies.
    Game_Player.prepend(Passability) unless Game_Player.ancestors.include?(Passability)
    MapIDGalarG6Native.singleton_class.prepend(WalkMask) unless MapIDGalarG6Native.singleton_class.ancestors.include?(WalkMask)
    @ready=true
  end
  def unbind!;@ready=false;true;end
  def check_signature(role,ids)
    return false unless ids.is_a?(Array)&&ids.size==3&&ids[0]>=384&&ids[1]>=384&&ids[2]==0
    floor,upper=ids[0],ids[1]
    (role.passages[floor]&15)==0&&role.terrain_tags[floor]==0&&
      (role.passages[upper]&15)==15&&role.terrain_tags[upper]==0
  end
  def scoped?(mid)
    ready? && mid==data::MAP_ID && MapIDGalarG6Native.context? && $game_map && $game_map.map_id==mid
  end
  def candidate?(mid,xy);mid==data::MAP_ID && @signatures && @signatures.key?(xy);end
  def native_dry_role?(xy)
    return false unless scoped?(data::MAP_ID)&&@signatures.key?(xy)
    raw=$game_map.instance_variable_get(:@map)
    return false unless raw && raw.tileset_id==data::ROLE_ID && [$game_map.width,$game_map.height]==[data::W,data::H]
    x,y=xy;ids=[0,1,2].map{|z|raw.data[x,y,z]}
    return false unless @signatures[xy]==ids
    MapIDGalarG6Native.borrow(data::MAP_ID) do
      role=$data_tilesets[data::ROLE_ID]
      role && check_signature(role,ids)
    end
  end
  def collision_clear?(xy)
    $game_map && !$game_map.events.values.any?{|e|[e.x,e.y]==xy&&!e.through&&!e.instance_variable_get(:@erased)}
  end
  def allowed_live?(mid,xy)
    return nil unless scoped?(mid)&&candidate?(mid,xy)
    MapIDGalarBayBeachGate.allow_candidate?(mid,*xy,water_bike_receipt:MapIDGalarSixthEighthGyms.water_mode? == true,
      native_dry_role:native_dry_role?(xy)==true,native_collision_clear:collision_clear?(xy)==true)
  end
  def base_walk?(xy);@base_walk && @base_walk[xy];end
  def base_water?(xy);@base_water && @base_water[xy];end
  module Passability
    def passable?(x,y,d,*args)
      o=MapIDGalarBayBeachNativeOverlay
      if equal?($game_player)&&$game_map&&o.scoped?($game_map.map_id)&&(off=D[d])
        mid=$game_map.map_id;from=[x,y];to=[x+off[0],y+off[1]]
        result=o.allowed_live?(mid,to)
        return result unless result.nil?
        if o.candidate?(mid,from)
          return false unless o.allowed_live?(mid,from)==true
          # Original blocked upper tile may reject leaving it. Permit only actual
          # signed base dry target and no live event; water delegates G6 bike guard.
          return o.collision_clear?(to)==true if o.base_walk?(to)
          return super if o.base_water?(to)
          return false
        end
      end
      super
    end
  end
  module WalkMask
    def walk?(mid,xy)
      r=MapIDGalarBayBeachNativeOverlay.allowed_live?(mid,xy)
      r.nil? ? super : r
    end
  end
end

