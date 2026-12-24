# frozen_string_literal: true
# Bancada: nenhuma travessia, deslocamento de evento ou edicao de save.
module PaldeaAtlasCaphLateralP48V2QA
  MAP=8062
  SIZE=[30,20].freeze
  GROUPS=[[[[6,10],[6,11],[7,10],[7,11]],[[6,12],[7,12]],[[5,10],[5,11],[6,9],[7,9],[8,10],[8,11]]]].freeze
  GROUPS.each{|g| g.each{|s| s.each(&:freeze).freeze}.freeze}
  EVENTS={1=>[16,11,"Paldea: Starfall caph camp_exit [QA]"].freeze,2=>[14,11,"Paldea: Starfall caph bell [QA]"].freeze,3=>[10,14,"Paldea: Starfall caph boss [QA]"].freeze}.freeze
  ARRIVAL=[16,12].freeze
  PINS={"Data/blue-paldea-campaign-android/Map8062.rxdata"=>"74f7f17e8f4e13764e5a4b1b432279abeb1e8543dbe4718e4e47988de9eaee35","Data/blue-paldea-campaign-android/Role8062.rxdata"=>"98e1535f3e840762272785001a073e512610078b3c643967a98e944d96214996","Graphics/Pictures/PaldeaApproved8062/000.png"=>"85eb32851f748a4c3de3bd5ee2ab5332504b9983f2db67b5d73b25438b8c06bc","Data/blue-paldea-campaign-android/Map8025.rxdata"=>"7c5f011361e1a6d1b0c2d1d6fec28e710110d6ab3285677c29acd08395e3ab1b","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8"}.freeze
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
    Paldea02.note("PALDEA_ATLAS_P48_V2 map=8062 opened=#{written.length}") unless written.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_P48_V2_APPLY_EXCEPTION",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasCaphLateralP48V2QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasCaphLateralP48V2QA::MAP
          PaldeaAtlasCaphLateralP48V2QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p48_8062_v2_qa,
      proc{|id,raw,role| PaldeaAtlasCaphLateralP48V2QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_P48_V2_READY map=8062")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_P48_V2_DISABLED",e)
    false
  end
end
PaldeaAtlasCaphLateralP48V2QA.bind!
