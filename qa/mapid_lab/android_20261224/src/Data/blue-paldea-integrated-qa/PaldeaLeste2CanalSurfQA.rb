# frozen_string_literal: true
# INACTIVE; explicit bind in owned clone only, after final atlas and story owners.
module PaldeaLeste2CanalSurfQA
  MID=8022
  SLOT=362
  NAME="PaldeaApprovedGeometry8022".freeze
  WATER=386
  WIDTH=71
  HEIGHT=51
  PATH=[[43,10],[43,11],[43,12],[44,12],[44,13],[44,14],[44,15],[44,16],[45,16],[45,17],[46,17],[46,18],[46,19],[45,19]].map(&:freeze).freeze
  CELLS=PATH[1...-1].freeze
  ENDS=[PATH.first,PATH.last].freeze
  EDGES=PATH.each_cons(2).flat_map{|a,b|[[a,b].freeze,[b,a].freeze]}.freeze
  DELTAS={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  LEGENDS="Data/blue-paldea-integrated-qa/MapIDLegends.rb".freeze
  PINS={
    "Data/blue-paldea-campaign-android/Map8022.rxdata"=>"1f6a13dde66b8fa7d004fb8b6248c097dfd55fadb3587a086d0308481b7a30c0",
    "Data/blue-paldea-campaign-android/Role8022.rxdata"=>"59643935a2d6fdf5fc79b47fc34f2f47aef4aa7a016688fdc73202dea809cff5",
    "Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8",
    "Data/blue-paldea-integrated-qa/PaldeaOpenSurroundings8022QA.rb"=>"d0b4870d447b69da00841d21ee180045554cb2ee4ef781e35f4344574905975f",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasFourteenMapsFromFinalPdfQA.rb"=>"e295ceca0d3a7bc079693af2b665cc1e10411e774781cc028070b6bcecef2698",
    "Data/blue-paldea-l5-expansion-qa/PaldeaL5ExpansionQA.rb"=>"11374cec852f2c3ee7f1877f7595fd9163ae86802c8203829838d5c363b872cd",
    "Data/blue-paldea-integrated-qa/PaldeaRouteTrainerR110LoteAtestadoQA.rb"=>"fb1a99778072e4b638d4abb6b907126449f430babb6fcad5ec285311e464df30",
    LEGENDS=>"aa6d407ee1ff740e09b26816fb23198b421d55d01795cc795ddfd6ee1e394d6a",
    "Graphics/Tilesets/PaldeaApprovedGeometry8022.png"=>"c52ddd21e2479646e60cd22d10b5b9227972f4633001b473d16c9b0d27abe29c",
    "Graphics/Pictures/PaldeaApproved8022/002.png"=>"6f5628468fc9a5e7a264f5beb69cfe8e99df481abb1322e284c82df60f2378d8",
    "Graphics/Pictures/PaldeaApproved8022/007.png"=>"9928ee0e59f15c1c4a9adaeb5a894de4eed9315101bd5fc92c26751a744c6e68",
    "Data/QA02Scripts.rxdata"=>"5fa62c6b33719c949201483dfda3ca7f55baa34cd6866213f2466b4d518bfb80",
    "Data/PluginScripts.rxdata"=>"f26052741aae78f33ad953350d644d606f1093fdc77417c0899d84a694ec901d"
  }.freeze
  def self.ready?; @bound==true;end
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-" &&
      defined?(PaldeaIntegrated) && PaldeaIntegrated.approved?(MID) &&
      PaldeaIntegrated.zoom(MID)==1 && PaldeaIntegrated::SLOTS[MID]==SLOT &&
      defined?(PaldeaAtlasFourteenMapsFromFinalPdfQA) &&
      PaldeaAtlasFourteenMapsFromFinalPdfQA.instance_variable_get(:@enabled)==true
  rescue StandardError,ScriptError
    false
  end
  def self.receipt?
    ready? && $PokemonGlobal && @receipt && defined?(PaldeaLegendsTrail) &&
      PaldeaLegendsTrail.method(:swim_receipt?)==@receipt && @receipt.call($PokemonGlobal)==true &&
      defined?(BlueRegionalPolicy) && BlueRegionalPolicy.state &&
      BlueRegionalPolicy.state.fetch("current",nil)=="PALDEA"
  rescue StandardError,ScriptError
    false
  end
  def self.pdf_exact?
    row=PaldeaAtlasFourteenMapsFromFinalPdfQA::ROWS[MID]
    return false unless row && row[0,3]==[24,WIDTH,HEIGHT] && row[3].is_a?(String) && row[4].is_a?(String)
    stride=(WIDTH+7)/8
    PATH.all? do |x,y|
      bit=1<<(x%8); at=y*stride+x/8
      (row[4].getbyte(at)&bit)==0 && !row[5].include?([x,y]) &&
        ((row[3].getbyte(at)&bit)!=0)==CELLS.include?([x,y])
    end
  end
  def self.tables_exact?(role,extended)
    n=extended ? 387 : 386
    return false unless role && [role.passages,role.priorities,role.terrain_tags].all?{|t|t.is_a?(Table)&&t.xsize==n&&t.ysize==1&&t.zsize==1&&t.respond_to?(:resize)}
    (0...386).all?{|i|role.passages[i]==(i==384 ? 15 : 0)&&role.priorities[i]==0&&role.terrain_tags[i]==0} &&
      (!extended || [role.passages[WATER],role.priorities[WATER],role.terrain_tags[WATER]]==[0,0,7])
  end
  def self.points_exact?(raw,water_tile)
    raw.is_a?(RPG::Map) && [raw.width,raw.height,raw.tileset_id]==[WIDTH,HEIGHT,SLOT] &&
      raw.events.is_a?(Hash) && PATH.all? do |x,y|
        raw.data[x,y,0]==(CELLS.include?([x,y]) ? water_tile : 385) &&
          raw.data[x,y,1]==0 && raw.data[x,y,2]==0 &&
          raw.events.values.none?{|e|[e.x,e.y]==[x,y]}
      end
  end
  def self.native_tag?
    t=GameData::TerrainTag.try_get(7)
    t && t.id_number==7 && t.can_surf && t.can_surf_freely && !t.waterfall && !t.ice && !t.ledge
  end
  def self.apply!(mid,raw,role)
    return false unless mid==MID && ready? && owned? && pdf_exact? && native_tag?
    return false unless role.is_a?(RPG::Tileset) && role.id==SLOT && role.tileset_name==NAME &&
      defined?(PaldeaWestRoadDraftProfile) && PaldeaWestRoadDraftProfile.row(MID)[:role].equal?(role)
    extended=tables_exact?(role,true)
    return false unless extended || tables_exact?(role,false)
    return true if raw.instance_variable_get(:@paldea_leste2_canal_qa)==true && extended && points_exact?(raw,WATER)
    return false unless points_exact?(raw,384)
    # Resize IN PLACE. Game_Map#updateTileset ran before :on_game_map_setup and holds
    # these same three mutable Table references; never swap their identity.
    tables=[role.passages,role.priorities,role.terrain_tags]
    done=[]
    begin
      unless extended
        tables.each{|t|t.resize(387)}
        role.passages[WATER]=0;role.priorities[WATER]=0;role.terrain_tags[WATER]=7
      end
      raise "canal role mismatch" unless tables_exact?(role,true)
      CELLS.each{|x,y|raw.data[x,y,0]=WATER;done<<[x,y]}
      raise "canal map mismatch" unless points_exact?(raw,WATER)
      raw.instance_variable_set(:@paldea_leste2_canal_qa,true)
      Paldea02.note("PALDEA_LESTE2_CANAL_SURF_APPLIED cells=12 role=386")
      true
    rescue StandardError,ScriptError=>e
      done.reverse_each{|x,y|raw.data[x,y,0]=384}
      tables.each{|t|t.resize(386) if t.xsize==387} unless extended
      raw.instance_variable_set(:@paldea_leste2_canal_qa,false)
      Paldea02.fail_at("PALDEA_LESTE2_CANAL_SURF_REFUSED",e)
      false
    end
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_LESTE2_CANAL_SURF_REFUSED",e)
    false
  end
  def self.live_ok?(map)
    return false unless ready? && owned? && map.is_a?(Game_Map) && map.map_id==MID &&
      map.tileset_id==SLOT && map.tileset_name==NAME && native_tag?
    raw=map.instance_variable_get(:@map)
    role=PaldeaWestRoadDraftProfile.row(MID)[:role]
    raw && raw.instance_variable_get(:@paldea_leste2_canal_qa)==true && points_exact?(raw,WATER) &&
      tables_exact?(role,true) && map.passages.equal?(role.passages) &&
      map.priorities.equal?(role.priorities) && map.terrain_tags.equal?(role.terrain_tags) &&
      map.events.is_a?(Hash) && map.events.values.none?{|e|PATH.include?([e.x,e.y])}
  rescue StandardError,ScriptError
    false
  end
  def self.scope?(map); ready? && map && map.map_id==MID;end
  def self.related?(a,b); CELLS.include?(a)||CELLS.include?(b);end
  def self.edge?(a,b); EDGES.include?([a,b]);end
  def self.step_ok?(map,a,b)
    live_ok?(map) && receipt? && $PokemonGlobal.surfing && edge?(a,b)
  end
  def self.hero_edge(hero, x, y, d)
    if d==0
      # Native Game_Character#jump queries passable?(destination_x,destination_y,0).
      [[hero.x,hero.y],[x,y]]
    elsif (v=DELTAS[d])
      [[x,y],[x+v[0],y+v[1]]]
    else
      [[hero.x,hero.y],[x,y]]
    end
  end
  def self.facing_edge
    return nil unless $game_player && (v=DELTAS[$game_player.direction])
    a=[$game_player.x,$game_player.y]
    [a,[a[0]+v[0],a[1]+v[1]]]
  end
  def self.entry?(ab)
    ab && ENDS.include?(ab[0]) && CELLS.include?(ab[1]) && edge?(*ab)
  end
  def self.launch_ready?
    ab=facing_edge;h=$game_player;m=$game_map;g=$PokemonGlobal;t=$game_temp
    scope?(m) && entry?(ab) && live_ok?(m) && receipt? && h && g && t &&
      !g.surfing && !g.diving && !g.partner && !g.forced_movement? &&
      !h.moving? && !h.jumping? && !h.through && h.can_ride_vehicle_with_follower? &&
      !t.in_battle && !t.in_menu && !t.player_transferring && !t.message_window_showing &&
      !(m.metadata && m.metadata.always_bicycle) && h.pbFacingTerrainTag.can_surf_freely &&
      $map_factory && $map_factory.getFacingCoords(h.x,h.y,h.direction)==ab[1]
  rescue StandardError,ScriptError
    false
  end
  module PlayerGuard
    def passable?(x,y,d,strict=false)
      if PaldeaLeste2CanalSurfQA.scope?(self.map)
        a,b=PaldeaLeste2CanalSurfQA.hero_edge(self,x,y,d)
        if PaldeaLeste2CanalSurfQA.related?(a,b)
          return false unless [0,2,4,6,8].include?(d) && PaldeaLeste2CanalSurfQA.step_ok?(self.map,a,b)
        end
      end
      super
    end
  end
  module MapGuard
    def passable?(x,y,d,event=nil)
      if PaldeaLeste2CanalSurfQA.scope?(self) && PaldeaLeste2CanalSurfQA::CELLS.include?([x,y])
        return false unless event && event.equal?($game_player) &&
          PaldeaLeste2CanalSurfQA.live_ok?(self) && PaldeaLeste2CanalSurfQA.receipt? && $PokemonGlobal.surfing
      end
      super
    end
    def passableStrict?(x,y,d,event=nil)
      if PaldeaLeste2CanalSurfQA.scope?(self) && PaldeaLeste2CanalSurfQA::CELLS.include?([x,y])
        return false unless event && event.equal?($game_player) &&
          PaldeaLeste2CanalSurfQA.live_ok?(self) && PaldeaLeste2CanalSurfQA.receipt? && $PokemonGlobal.surfing
      end
      super
    end
  end
  module Launch
    private
    def pbSurf(*args,&block)
      ab=PaldeaLeste2CanalSurfQA.facing_edge
      return super unless PaldeaLeste2CanalSurfQA.scope?($game_map) && ab && PaldeaLeste2CanalSurfQA.related?(*ab)
      return false unless PaldeaLeste2CanalSurfQA.entry?(ab)
      unless PaldeaLeste2CanalSurfQA.receipt?
        pbMessage("Seu parceiro ainda não consegue atravessar este canal.")
        return false
      end
      return false unless PaldeaLeste2CanalSurfQA.launch_ready?
      return false unless pbConfirmMessage("Atravessar este canal nadando?")
      pbStartSurfing
    end
    def pbStartSurfing(*args,&block)
      ab=PaldeaLeste2CanalSurfQA.facing_edge
      return super unless PaldeaLeste2CanalSurfQA.scope?($game_map) && ab && PaldeaLeste2CanalSurfQA.related?(*ab)
      return false unless PaldeaLeste2CanalSurfQA.launch_ready?
      super
      ok=$PokemonGlobal.surfing && [$game_player.x,$game_player.y]==ab[1]
      pbCancelVehicles unless ok # native cancellation on failed native jump, never set a flag manually.
      ok
    end
    def pbEndSurf(*args,&block)
      ab=PaldeaLeste2CanalSurfQA.facing_edge
      return super unless PaldeaLeste2CanalSurfQA.scope?($game_map) && ab && PaldeaLeste2CanalSurfQA::CELLS.include?(ab[0])
      return false unless PaldeaLeste2CanalSurfQA::ENDS.include?(ab[1]) && PaldeaLeste2CanalSurfQA.step_ok?($game_map,*ab)
      super
    end
  end
  def self.bind!(crypto,approved_copy:false)
    return true if ready?
    return false unless approved_copy.equal?(true) && owned? && native_tag? &&
      defined?(Table) && Table.instance_methods.include?(:resize) &&
      defined?(PaldeaLegendsTrail) && PaldeaLegendsTrail.respond_to?(:swim_receipt?) &&
      defined?(Game_Map) && defined?(Game_Player)
    receipt=PaldeaLegendsTrail.method(:swim_receipt?)
    loc=receipt.source_location
    return false unless receipt.owner.equal?(PaldeaLegendsTrail.singleton_class) && loc &&
      File.expand_path(loc[0])==File.expand_path(LEGENDS) && loc[1]==269 && pdf_exact?
    PINS.each{|p,h|PaldeaAndroidDisposableProfile.verify!(p,h,crypto,32_000_000)}
    @receipt=receipt
    Game_Player.prepend(PlayerGuard) unless Game_Player.ancestors.include?(PlayerGuard)
    Game_Map.prepend(MapGuard) unless Game_Map.ancestors.include?(MapGuard)
    Object.prepend(Launch) unless Object.ancestors.include?(Launch)
    EventHandlers.add(:on_game_map_setup,:paldea_leste2_canal_surf_qa,proc{|id,raw,role|apply!(id,raw,role)})
    @bound=true
    Paldea02.note("PALDEA_LESTE2_CANAL_SURF_READY")
    true
  rescue StandardError,ScriptError=>e
    @bound=false;@receipt=nil
    Paldea02.fail_at("PALDEA_LESTE2_CANAL_SURF_BIND_REFUSED",e)
    false
  end
end
