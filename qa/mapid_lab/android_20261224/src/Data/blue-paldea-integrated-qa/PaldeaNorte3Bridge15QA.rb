# QA candidate only, not self-binding. 15 minimal cells inside 21 authorized.
# No asset files edited: use central plank deck of pinned existing annex 8116 image.
module PaldeaNorte3Bridge15QA
  MAP=8026
  SIZE=[48,43].freeze
  CLOSED=[384,0,0].freeze
  OPEN=[385,0,0].freeze
  ASSET="Graphics/Pictures/PaldeaL5New8116/003.png".freeze
  SRC=[320,96,32,192].freeze
  XY=[29*32,15*32].freeze
  CELLS=[[29,18].freeze,[29,19].freeze,[32,24].freeze,[32,25].freeze,[31,25].freeze,[31,26].freeze,[31,27].freeze,[30,28].freeze,[29,29].freeze,[29,30].freeze,[29,31].freeze,[29,32].freeze,[29,33].freeze,[28,34].freeze,[27,34].freeze].freeze
  HELD=[[35,21].freeze,[35,22].freeze,[35,23].freeze,[34,23].freeze,[34,24].freeze,[33,24].freeze].freeze
  PATH=[[29,15].freeze,[29,16].freeze,[29,17].freeze,[29,18].freeze,[29,19].freeze,[29,20].freeze,[30,20].freeze,[31,20].freeze,[31,21].freeze,[32,21].freeze,[32,22].freeze,[32,23].freeze,[32,24].freeze,[32,25].freeze,[31,25].freeze,[31,26].freeze,[31,27].freeze,[31,28].freeze,[30,28].freeze,[30,29].freeze,[29,29].freeze,[29,30].freeze,[29,31].freeze,[29,32].freeze,[29,33].freeze,[29,34].freeze,[28,34].freeze,[27,34].freeze,[26,34].freeze,[26,35].freeze,[26,36].freeze,[26,37].freeze,[26,38].freeze].freeze
  PINS={"Data/blue-paldea-campaign-android/Map8026.rxdata"=>"ffc76ce0a127e451b291e1c5ecd2d89b9b980e58f25087ce2cee018cd87e8117","Data/blue-paldea-campaign-android/Role8026.rxdata"=>"7cf3871344d332caa7a1fb778aa2867e7091de521e813db00e7f1c7c16d982e4","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Graphics/Pictures/PaldeaL5New8116/003.png"=>"e4b6fa5b34a7e061cef239a0592214b69526cb7a46f8cd3adbac5dda4ca6a938","Data/blue-paldea-integrated-qa/PaldeaFreeWalkRuchbah8026QA.rb"=>"02c4399b00d6e2834a91109a504a50b444a9e5355c8f5be9ecc233b50ad9ad97","Data/blue-paldea-integrated-qa/PaldeaAtlasNorte3SnowP28QA.rb"=>"88b31bdd5aa9072628334619362fd3ccd008939416bcfc088285f62214a1b86e","Data/blue-paldea-integrated-qa/PaldeaAtlasSixMapsFromFinalPdfQA.rb"=>"0d949be46c3fed1cceea89daf3d9ab63af394400df72632322b35d51051c6fc2"}.freeze
  EVENTS={1=>[27,12,"Paldea: Starfall ruchbah guard [QA]"].freeze,
          2=>[25,11,"Paldea: Starfall ruchbah camp_door [QA]"].freeze,
          139=>[26,39,"Paldea: 8026 > 8040"].freeze}.freeze
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.tile(raw,x,y)
    [raw.data[x,y,0],raw.data[x,y,1],raw.data[x,y,2]]
  end
  def self.validate?(id,raw,role,live=nil)
    return false unless @ready && @bitmap && !@bitmap.disposed? && owned? && id==MAP &&
      defined?(PaldeaIntegrated) && PaldeaIntegrated.approved?(id) && PaldeaIntegrated.zoom(id)==1 &&
      raw.is_a?(RPG::Map) && [raw.width,raw.height]==SIZE
    return false unless role && (role.passages[384]&15)==15 && (role.passages[385]&15)==0 &&
      role.priorities[384]==0 && role.priorities[385]==0 &&
      role.terrain_tags[384]==0 && role.terrain_tags[385]==0
    return false unless EVENTS.all?{|n,v| e=raw.events[n];e && [e.x,e.y,e.name]==v}
    return false unless HELD.all?{|x,y|tile(raw,x,y)==CLOSED}
    occupied=raw.events.values + (live ? live.events.values : [])
    return false if occupied.any?{|e|PATH.include?([e.x,e.y])}
    return false unless PATH.reject{|p|CELLS.include?(p)}.all?{|x,y|tile(raw,x,y)==OPEN}
    now=CELLS.map{|x,y|tile(raw,x,y)}
    return now.all?{|v|v==CLOSED} || now.all?{|v|v==OPEN}
  rescue StandardError,ScriptError
    false
  end
  def self.apply!(id,raw,role,live=nil)
    return false unless validate?(id,raw,role,live)
    return true if CELLS.all?{|x,y|tile(raw,x,y)==OPEN}
    written=[]
    begin
      CELLS.each do |x,y|
        raw.data[x,y,0]=385
        written << [x,y]
      end
    rescue StandardError,ScriptError
      written.reverse_each{|x,y|raw.data[x,y,0]=384}
      return false
    end
    true
  end
  def self.bitmap
    return @bitmap
  end
  # Rollback is deliberately not exposed as a live action: remove module/boot
  # and restore preimages only after the player has left this area.
  module CachedMap
    def load_map(*a,**k,&b)
      v=super
      if PaldeaNorte3Bridge15QA.owned? && $map_factory && $map_factory.respond_to?(:maps)
        $map_factory.maps.each do |live|
          next unless live && live.map_id==PaldeaNorte3Bridge15QA::MAP
          unless PaldeaNorte3Bridge15QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
            Paldea02.note("NORTE3_BRIDGE15_CACHED_REFUSED")
          end
        end
      end
      v
    end
  end
  module Visual
    def initialize(*a,**k,&b)
      super
      return unless @map && @map.map_id==PaldeaNorte3Bridge15QA::MAP
      return unless PaldeaNorte3Bridge15QA.owned?
      raw=@map.instance_variable_get(:@map)
      ready=PaldeaNorte3Bridge15QA.validate?(@map.map_id,raw,@map,@map)
      return unless ready && PaldeaNorte3Bridge15QA::CELLS.all?{|x,y|PaldeaNorte3Bridge15QA.tile(raw,x,y)==PaldeaNorte3Bridge15QA::OPEN}
      # Shared preflighted bitmap, sprite alone owns lifecycle.
      sprite=Sprite.new(Spriteset_Map.viewport)
      begin
        sprite.bitmap=PaldeaNorte3Bridge15QA.bitmap
        sprite.src_rect.set(*PaldeaNorte3Bridge15QA::SRC)
        sprite.z=-10
        @paldea_norte3_bridge15=sprite
        move_norte3_bridge15
      rescue StandardError,ScriptError
        sprite.dispose unless sprite.disposed?
        @paldea_norte3_bridge15=nil
        # Never silently render an invisible crossing. Report failure and stop.
        Paldea02.note("NORTE3_BRIDGE15_VISUAL_REFUSED")
        raise
      end
    end
    def update(*a,**k,&b)
      v=super
      move_norte3_bridge15
      v
    end
    def dispose(*a,**k,&b)
      s=@paldea_norte3_bridge15
      @paldea_norte3_bridge15=nil
      s.dispose if s && !s.disposed?
      super
    end
    private
    def move_norte3_bridge15
      s=@paldea_norte3_bridge15
      return unless s && !s.disposed?
      x,y=PaldeaNorte3Bridge15QA::XY
      s.x=x-(@map.display_x/Game_Map::X_SUBPIXELS).round
      s.y=y-(@map.display_y/Game_Map::Y_SUBPIXELS).round
    end
  end
  def self.bind!(crypto)
    return true if @ready
    return false unless owned? && defined?(PaldeaAndroidDisposableProfile) &&
      defined?(Game_Map) && defined?(Spriteset_Map) && defined?(Game) &&
      Game_Map::TILE_WIDTH==32 && Game_Map::TILE_HEIGHT==32
    PINS.each{|p,h|PaldeaAndroidDisposableProfile.verify!(p,h,crypto,32_000_000)}
    @bitmap=Bitmap.new(ASSET)
    raise "Norte3 bridge raster dimensions" unless [@bitmap.width,@bitmap.height]==[512,352]
    @ready=true
    EventHandlers.add(:on_game_map_setup,:paldea_norte3_bridge15_qa,
      proc{|id,raw,role|apply!(id,raw,role) if id==MAP})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Spriteset_Map.prepend(Visual) unless Spriteset_Map.ancestors.include?(Visual)
    true
  rescue StandardError,ScriptError=>e
    @ready=false
    @bitmap.dispose if @bitmap && !@bitmap.disposed?
    @bitmap=nil
    Paldea02.fail_at("NORTE3_BRIDGE15_BIND_REFUSED",e) if defined?(Paldea02)
    false
  end
end
