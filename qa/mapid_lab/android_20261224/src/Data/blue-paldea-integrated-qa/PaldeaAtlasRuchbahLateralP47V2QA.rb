# frozen_string_literal: true
# Bancada: nenhuma travessia, deslocamento de evento ou edicao de save.
module PaldeaAtlasRuchbahLateralP47V2QA
  MAP=8061
  SIZE=[18,16].freeze
  GROUPS=[[[[10,12],[11,12]],[[10,11],[11,11]],[[9,12],[10,13],[11,13],[12,12]]]].freeze
  GROUPS.each{|g| g.each{|s| s.each(&:freeze).freeze}.freeze}
  EVENTS={1=>[8,9,"Paldea: Starfall ruchbah camp_exit [QA]"].freeze,2=>[10,9,"Paldea: Starfall ruchbah bell [QA]"].freeze,3=>[12,10,"Paldea: Starfall ruchbah boss [QA]"].freeze}.freeze
  ARRIVAL=[8,10].freeze
  PINS={"Data/blue-paldea-campaign-android/Map8061.rxdata"=>"5ba2e8ba405eb3370137125a2f462eb84d2b1de20df076d328ac766df6988dd3","Data/blue-paldea-campaign-android/Role8061.rxdata"=>"880219dc9c09d4d827203f9c6c84228213ac0d3c7de2296b0b87a81282acbcb2","Graphics/Pictures/PaldeaApproved8061/000.png"=>"08a0ebe271c981a41b3eee3a6e607ad8e969f5290a4925008f16ef333a0c4af1","Data/blue-paldea-campaign-android/Map8026.rxdata"=>"ffc76ce0a127e451b291e1c5ecd2d89b9b980e58f25087ce2cee018cd87e8117","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8"}.freeze
  CLOSED=[384,0,0].freeze
  OPEN=[385,0,0].freeze
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.apply!(id, raw, role, live=nil)
    return false unless @enabled && id==MAP && owned? &&
      defined?(PaldeaIntegrated) && PaldeaIntegrated.approved?(id) &&
      raw.is_a?(RPG::Map) && [raw.width,raw.height]==SIZE
    return false unless role && (role.passages[384]&15)==15 &&
      (role.passages[385]&15)==0 && role.priorities[384]==0 &&
      role.priorities[385]==0 && role.terrain_tags[384]==0 && role.terrain_tags[385]==0
    return false unless EVENTS.all?{|i,sig| e=raw.events[i]; e && [e.x,e.y,e.name]==sig}
    occupied=raw.events.values
    occupied=occupied+live.events.values if live
    data=raw.data
    tile=proc{|x,y| [data[x,y,0],data[x,y,1],data[x,y,2]]}
    return false unless PaldeaIntegrated.zoom(MAP)==2 && tile.call(*ARRIVAL)==OPEN
    planned=[]
    GROUPS.each do |cells,anchors,rim|
      next unless anchors.all?{|x,y| tile.call(x,y)==OPEN} &&
        rim.all?{|x,y| tile.call(x,y)==CLOSED}
      next if occupied.any?{|e| cells.any?{|x,y| (e.x-x).abs+(e.y-y).abs<=2}}
      now=cells.map{|x,y| tile.call(x,y)}
      next if now.all?{|v| v==OPEN}
      next unless now.all?{|v| v==CLOSED}
      planned.concat(cells)
    end
    written=[]
    begin
      planned.each do |x,y|
        data[x,y,0]=385
        written << [x,y]
      end
    rescue StandardError,ScriptError
      written.reverse_each{|x,y| data[x,y,0]=384}
      raise
    end
    Paldea02.note("PALDEA_ATLAS_P47_V2 map=8061 opened=#{written.length}") unless written.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_P47_V2_APPLY_EXCEPTION",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasRuchbahLateralP47V2QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasRuchbahLateralP47V2QA::MAP
          PaldeaAtlasRuchbahLateralP47V2QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
        end
      end
      result
    end
  end
  def self.bind!
    return false unless owned?
    crypto=BlueMapIDKalosStartSeal.crypto
    PINS.each{|f,h| PaldeaAndroidDisposableProfile.verify!(f,h,crypto,4_000_000)}
    @enabled=true
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p47_8061_v2_qa,
      proc{|id,raw,role| PaldeaAtlasRuchbahLateralP47V2QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_P47_V2_READY map=8061")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_P47_V2_DISABLED",e)
    false
  end
end
PaldeaAtlasRuchbahLateralP47V2QA.bind!
