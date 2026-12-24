# frozen_string_literal: true
# Bancada: nenhuma travessia, deslocamento de evento ou edicao de save.
module PaldeaAtlasLeste1GrassP23QA
  MAP=8021
  SIZE=[96,52].freeze
  GROUPS=[[[[45,8],[45,9],[46,8]],[[44,8],[44,9]],[[45,7],[45,10],[46,7],[46,9],[47,8]]]].freeze
  GROUPS.each{|g| g.each{|s| s.each(&:freeze).freeze}.freeze}
  EVENTS={1=>[33,29,"Paldea: Starfall schedar guard [QA]"].freeze,2=>[33,27,"Paldea: Starfall schedar camp_door [QA]"].freeze,111=>[76,3,"Paldea: 8021 > 8004"].freeze,112=>[18,1,"Paldea: 8021 > 8022"].freeze}.freeze
  PINS={"Data/blue-paldea-campaign-android/Map8021.rxdata"=>"47a3d9f80d635aee61c466f84e3f9616ae86b87d311419af3fac31b6d93398f8","Data/blue-paldea-campaign-android/Role8021.rxdata"=>"e605328f8cd49b8161eb32f616bc22550a399cc90f7100b76fdd574570672ba9","Graphics/Pictures/PaldeaApproved8021/002.png"=>"7a36da371eae0356d2dafad0f7c5daeeb6897c4959ecf8317dd3b0877a3d4d0f","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Data/blue-paldea-integrated-qa/PaldeaOpenEast8021QA.rb"=>"aada3cbe9d3463c955abb3d051f9130bc5f498a85adabefeee74427682203d9f","Data/blue-paldea-integrated-qa/PaldeaRouteTrainerR68PalomaQA.rb"=>"aca95ce223f2e6d320fcc8151f0838fadf2dc3a69673233a380b698b1554740b","Data/blue-paldea-integrated-qa/PaldeaGroundItemsR67ExtQA.rb"=>"b7aefbf1f8fcf9de85ed6db73ca149c5518a38ab44a1810709351f49a0252864"}.freeze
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
    return false unless PaldeaIntegrated.zoom(MAP)==1 && (defined?(PaldeaOpenEast8021QA) && PaldeaOpenEast8021QA.instance_variable_get(:@enabled)==true)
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
    Paldea02.note("PALDEA_ATLAS_P23 map=8021 opened=#{written.length}") unless written.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_P23_APPLY_EXCEPTION",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasLeste1GrassP23QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasLeste1GrassP23QA::MAP
          PaldeaAtlasLeste1GrassP23QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p23_8021_qa,
      proc{|id,raw,role| PaldeaAtlasLeste1GrassP23QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_P23_READY map=8021")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_P23_DISABLED",e)
    false
  end
end
PaldeaAtlasLeste1GrassP23QA.bind!
