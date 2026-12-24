# frozen_string_literal: true
# Bancada: nenhuma travessia, deslocamento de evento ou edicao de save.
module PaldeaAtlasSchedarLateralP45V2QA
  MAP=8059
  SIZE=[24,24].freeze
  GROUPS=[[[[8,12],[8,13],[8,14],[8,15],[8,16],[8,17],[9,12],[9,13],[9,14],[9,15],[9,16],[9,17],[10,12],[10,13],[10,14],[10,15],[10,16],[10,17],[11,12],[11,13],[11,14],[11,15],[11,16],[11,17],[12,14],[12,15],[12,16],[12,17],[13,14],[13,15],[13,16],[13,17],[14,16],[14,17],[15,16],[15,17]],[[14,14],[14,15],[15,15],[16,16],[16,17]],[[7,12],[7,13],[7,14],[7,15],[7,16],[7,17],[8,11],[8,18],[9,11],[9,18],[10,11],[10,18],[11,11],[11,18],[12,12],[12,13],[12,18],[13,13],[13,18],[14,18],[15,18]]]].freeze
  GROUPS.each{|g| g.each{|s| s.each(&:freeze).freeze}.freeze}
  EVENTS={1=>[14,11,"Paldea: Starfall schedar camp_exit [QA]"].freeze,2=>[16,11,"Paldea: Starfall schedar bell [QA]"].freeze,3=>[18,18,"Paldea: Starfall schedar boss [QA]"].freeze}.freeze
  ARRIVAL=[14,12].freeze
  PINS={"Data/blue-paldea-campaign-android/Map8059.rxdata"=>"8cd5b87afde3e1aad2b96c3dac577b704d558f832933374579a7ed7dddd71f99","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Data/blue-paldea-campaign-android/Role8059.rxdata"=>"18f6478c75029a29f8bd4fbbe27039642455964162098cf38c734a639183dfc7","Graphics/Pictures/PaldeaApproved8059/000.png"=>"bd291e7d12f97a99d52604d0f9cd14f5d80a678d692220c62e379342aec0130d","Data/blue-paldea-campaign-android/Map8021.rxdata"=>"47a3d9f80d635aee61c466f84e3f9616ae86b87d311419af3fac31b6d93398f8"}.freeze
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
    Paldea02.note("PALDEA_ATLAS_P45_V2 map=8059 opened=#{written.length}") unless written.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_P45_V2_APPLY_EXCEPTION",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasSchedarLateralP45V2QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasSchedarLateralP45V2QA::MAP
          PaldeaAtlasSchedarLateralP45V2QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p45_8059_v2_qa,
      proc{|id,raw,role| PaldeaAtlasSchedarLateralP45V2QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_P45_V2_READY map=8059")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_P45_V2_DISABLED",e)
    false
  end
end
PaldeaAtlasSchedarLateralP45V2QA.bind!
