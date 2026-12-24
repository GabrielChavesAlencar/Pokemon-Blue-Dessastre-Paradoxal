# frozen_string_literal: true
# Bancada: nenhuma travessia, deslocamento de evento ou edicao de save.
module PaldeaAtlasAlfornadaHallAndCourtP12QA
  MAP=8010
  SIZE=[113,56].freeze
  GROUPS=[[[[95,12],[96,12],[97,12],[97,13],[98,13]],[[94,12]],[[95,11],[95,13],[96,11],[96,13],[97,11],[97,14],[98,12],[98,14],[99,13]]],[[[91,13],[91,14],[92,12],[92,13],[93,12]],[[94,12]],[[90,13],[90,14],[91,12],[91,15],[92,11],[92,14],[93,11],[93,13]]],[[[45,27],[46,27],[47,27],[48,26],[48,27],[48,28]],[[44,27],[45,28]],[[45,26],[46,26],[46,28],[47,26],[47,28],[48,25],[48,29],[49,26],[49,27],[49,28]]]].freeze
  GROUPS.each{|g| g.each{|s| s.each(&:freeze).freeze}.freeze}
  EVENTS={1=>[44,25,"Paldea: Alfornada gym reception door [QA]"].freeze,2=>[94,21,"Paldea: Exit Alfornada reception [QA]"].freeze,3=>[42,27,"Paldea: Dendra and Medicham [QA]"].freeze,4=>[44,29,"Paldea: Gym Trainer Emily [QA]"].freeze,5=>[49,30,"Paldea: Gym Trainer Rafael [QA]"].freeze,6=>[48,31,"Paldea: Tulip at the Alfornada court [QA]"].freeze,7=>[94,9,"Paldea: Alfornada gym reception [QA]"].freeze}.freeze
  PRIOR_PILOT=[[87,17],[87,18],[87,19],[88,17],[88,18],[88,19]].map(&:freeze).freeze
  PINS={"Data/blue-paldea-campaign-android/Map8010.rxdata"=>"e108d9ca90050cbba4bacf3b1289db8c49cc25994c30cb0a00f5555ff5ac8cef","Data/blue-paldea-integrated-qa/PaldeaOpenAlfornada8010QA.rb"=>"aa5f7121656576d32ca6c5d81674347b73df8e9629399763b793bce7cc6c43a8","Data/blue-paldea-integrated-qa/PaldeaAtlasP15Olival2212QA.rb"=>"ddbb9966f25010063a7fdfaa4d9a6cda604cf760890adc2a6b479d5ea5ad0b79","Data/blue-paldea-campaign-android/Role8010.rxdata"=>"b6995123a2a6945500cdadf4733bc335cc28f5c55b233ba098ab26609c66bf97","Graphics/Pictures/PaldeaApproved8010/005.png"=>"16524acfaccf69d89392a8bb71b9df1b03e065f78b29719e71585b8ba18e7cc4","Graphics/Pictures/PaldeaApproved8010/006.png"=>"793bf9e68b6edc31a2a051d7a3df41c60ff80bdbcc191b3354a0619ecb2a45f2","Graphics/Pictures/PaldeaApproved8010/010.png"=>"009889d9d9aa7deb61c9cb27736733e4dbd6cd7d5086b910d873bc862c5f77c6","Graphics/Pictures/PaldeaApproved8010/011.png"=>"9c19efb274492d728bb3258f94fff41134485006c847bb2beed7ca7e34ceafb2"}.freeze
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
    return false unless PRIOR_PILOT.all?{|x,y| tile.call(x,y)==OPEN}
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
    Paldea02.note("PALDEA_ATLAS_P12 map=8010 opened=#{written.length}") unless written.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_P12_APPLY_EXCEPTION",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasAlfornadaHallAndCourtP12QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasAlfornadaHallAndCourtP12QA::MAP
          PaldeaAtlasAlfornadaHallAndCourtP12QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p12_8010_qa,
      proc{|id,raw,role| PaldeaAtlasAlfornadaHallAndCourtP12QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_P12_READY map=8010")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_P12_DISABLED",e)
    false
  end
end
PaldeaAtlasAlfornadaHallAndCourtP12QA.bind!
