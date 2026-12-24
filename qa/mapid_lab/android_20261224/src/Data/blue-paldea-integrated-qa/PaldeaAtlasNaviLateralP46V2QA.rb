# frozen_string_literal: true
# Bancada: nenhuma travessia, deslocamento de evento ou edicao de save.
module PaldeaAtlasNaviLateralP46V2QA
  MAP=8060
  SIZE=[30,20].freeze
  GROUPS=[[[[26,10],[26,11],[27,10],[27,11]],[[25,10],[25,11]],[[26,9],[26,12],[27,9],[27,12],[28,10],[28,11]]]].freeze
  GROUPS.each{|g| g.each{|s| s.each(&:freeze).freeze}.freeze}
  EVENTS={1=>[5,12,"Paldea: Starfall navi camp_exit [QA]"].freeze,2=>[12,9,"Paldea: Starfall navi bell [QA]"].freeze,3=>[22,9,"Paldea: Starfall navi boss [QA]"].freeze}.freeze
  ARRIVAL=[8,12].freeze
  PINS={"Data/blue-paldea-campaign-android/Map8060.rxdata"=>"582f559a1c4c0b0ebc6343b316828553b14d2d8883b94a4e45b68b29cd4ca01a","Data/blue-paldea-campaign-android/Role8060.rxdata"=>"f688cd45633222efe112aa9289cc07dcd850df0c998270ccc7bfd0566eb13658","Graphics/Pictures/PaldeaApproved8060/000.png"=>"ab488a6ef4778e82dfc12e5576373eb29b47297e14dae72bdda39b1102446208","Data/blue-paldea-campaign-android/Map8038.rxdata"=>"0ecafd4e652b3015aced36d3aca511b0a060f21e1f49fb9bc0f207c59765b656","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8"}.freeze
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
    Paldea02.note("PALDEA_ATLAS_P46_V2 map=8060 opened=#{written.length}") unless written.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_P46_V2_APPLY_EXCEPTION",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasNaviLateralP46V2QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasNaviLateralP46V2QA::MAP
          PaldeaAtlasNaviLateralP46V2QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p46_8060_v2_qa,
      proc{|id,raw,role| PaldeaAtlasNaviLateralP46V2QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_P46_V2_READY map=8060")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_P46_V2_DISABLED",e)
    false
  end
end
PaldeaAtlasNaviLateralP46V2QA.bind!
