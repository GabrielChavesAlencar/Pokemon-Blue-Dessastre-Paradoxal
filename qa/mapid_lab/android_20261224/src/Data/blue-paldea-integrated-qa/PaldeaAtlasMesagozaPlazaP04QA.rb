# frozen_string_literal: true
# Bancada: nenhuma travessia, deslocamento de evento ou edicao de save.
module PaldeaAtlasMesagozaPlazaP04QA
  MAP=8002
  SIZE=[100,89].freeze
  GROUPS=[[[[42,52],[43,49],[43,50],[43,51],[43,52],[43,53],[43,54],[43,55]],[[44,49],[44,50],[44,51],[44,52],[44,53],[44,54],[44,55]],[[41,52],[42,49],[42,50],[42,51],[42,53],[42,54],[42,55],[43,48],[43,56]]],[[[56,49],[56,50],[56,51],[56,52],[56,53],[56,54],[56,55],[57,52]],[[55,49],[55,50],[55,51],[55,52],[55,53],[55,54],[55,55]],[[56,48],[56,56],[57,49],[57,50],[57,51],[57,53],[57,54],[57,55],[58,52]]]].freeze
  GROUPS.each{|g| g.each{|s| s.each(&:freeze).freeze}.freeze}
  EVENTS={2=>[47,46,"Paldea: Team Star Shroodle [QA]"].freeze,3=>[49,46,"Paldea: Nemona offers the Tera Orb [QA]"].freeze,4=>[51,46,"Paldea: Team Star Yungoos [QA]"].freeze,5=>[50,47,"Paldea: Penny before the Academy [QA]"].freeze,6=>[49,42,"Paldea: stairs toward the Academy [QA]"].freeze}.freeze
  PINS={"Data/blue-paldea-opening/Map8002.rxdata"=>"cf67d884af2f1102ccc9aae296289b20d093a219c243b64c3b28613560bf6f10","Data/blue-paldea-integrated-qa/PaldeaOpenMesagozaQA.rb"=>"2681f213029fd385723a76b96503b87cc09cff5c3a2cf3c872fa46477ff925ce","Data/blue-paldea-integrated-qa/PaldeaOpenMesagozaNorthQA.rb"=>"4f77f6f5ccb495ed47642e9978373f5e8e847c1f6a9117bd318fda342517a678","Graphics/Pictures/PaldeaApproved8002/023.png"=>"8ae137be697e63c1e45b0697e7281964ca16229067071e8553d665e6d0823d9d","Graphics/Pictures/PaldeaApproved8002/024.png"=>"948d0e9110928d1b7cac53f3b4a5d583bb434835689dce5191705c2bea1bd3e9"}.freeze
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
    Paldea02.note("PALDEA_ATLAS_P04 map=8002 opened=#{written.length}") unless written.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_P04_APPLY_EXCEPTION",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasMesagozaPlazaP04QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasMesagozaPlazaP04QA::MAP
          PaldeaAtlasMesagozaPlazaP04QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_p04_8002_qa,
      proc{|id,raw,role| PaldeaAtlasMesagozaPlazaP04QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_P04_READY map=8002")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_P04_DISABLED",e)
    false
  end
end
PaldeaAtlasMesagozaPlazaP04QA.bind!
