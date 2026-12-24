# frozen_string_literal: true
# Bancada: nenhuma travessia, deslocamento de evento ou edicao de save.
module PaldeaAtlasLevinciaHallP07QA
  MAP=8005
  SIZE=[133,94].freeze
  GROUPS=[[[[111,13],[111,14],[112,12],[112,13]],[[113,12],[113,13]],[[110,13],[110,14],[111,12],[111,15],[112,11],[112,14]]],[[[117,12],[117,13],[118,13]],[[116,12],[116,13]],[[117,11],[117,14],[118,12],[118,14],[119,13]]]].freeze
  GROUPS.each{|g| g.each{|s| s.each(&:freeze).freeze}.freeze}
  EVENTS={2=>[114,21,"Paldea: Exit Levincia reception [QA]"].freeze,3=>[115,9,"Paldea: Levincia livestream registration [QA]"].freeze}.freeze
  PINS={"Data/blue-paldea-campaign-android/Map8005.rxdata"=>"8ad8b7a2887be83b32427438e86c86d9a4a8f75f5dd8b746f35134787a0f9201","Data/blue-paldea-integrated-qa/PaldeaOpenLevincia8005QA.rb"=>"b55fe2df01878ba936e5390d6426274c4b54af6ca162ce84756379cbf1b60564","Data/blue-paldea-campaign-android/Role8005.rxdata"=>"54932afa32a4af3018c93e03b09a5b98f2557e7445eebcf41b8ed09a1b1aa09c","Graphics/Pictures/PaldeaApproved8005/006.png"=>"bf5bf47e87b7eb3719f36cc6954a33e9ee3a24dda1526e42f83af29095be9926","Graphics/Pictures/PaldeaApproved8005/007.png"=>"424e9e75d3d908363226f2b0c3f409f6710cca2ef2d8215d87a0e4fc24ca09bc"}.freeze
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
    planned=[]
    GROUPS.each do |cells,anchors,rim|
      return false unless anchors.all?{|x,y| tile.call(x,y)==OPEN} &&
        rim.all?{|x,y| tile.call(x,y)==CLOSED}
      return false if occupied.any?{|e| cells.any?{|x,y| (e.x-x).abs+(e.y-y).abs<=2}}
      now=cells.map{|x,y| tile.call(x,y)}
      next if now.all?{|v| v==OPEN}
      return false unless now.all?{|v| v==CLOSED}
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
    Paldea02.note("PALDEA_ATLAS_P07 map=8005 opened=#{written.length}") unless written.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_P07_APPLY_EXCEPTION",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasLevinciaHallP07QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasLevinciaHallP07QA::MAP
          PaldeaAtlasLevinciaHallP07QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p07_8005_qa,
      proc{|id,raw,role| PaldeaAtlasLevinciaHallP07QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_P07_READY map=8005")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_P07_DISABLED",e)
    false
  end
end
PaldeaAtlasLevinciaHallP07QA.bind!
