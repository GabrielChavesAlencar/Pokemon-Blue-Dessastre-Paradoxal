# frozen_string_literal: true
# Reversible data-only terrain experiment. Never activate outside the owned QA clone.
module PaldeaOpenPortoSul8007QA
  TABLES={
    8007=>[54,65,[[11,45,45],[12,45,47],[12,51,52],[13,46,47],[13,50,52],[14,46,47],[14,50,52],[15,36,36],[16,36,36],[16,42,44],[17,32,36],[17,42,44],[18,32,32],[18,37,39],[18,42,44],[19,29,32],[19,37,44],[20,29,32],[20,43,44],[20,46,48],[20,51,52],[21,29,31],[21,43,43],[21,46,46],[21,50,52],[22,29,32],[22,45,45],[22,51,52],[23,24,32],[23,51,52],[24,24,33],[24,51,52],[25,24,33],[25,45,45],[25,51,52],[26,45,52],[27,45,49],[27,52,52],[28,47,49],[29,49,49],[30,49,49],[31,47,49],[32,47,49],[33,47,50],[34,47,52],[35,36,40],[35,48,52],[36,48,52],[37,42,52],[38,42,52],[39,35,35],[39,42,49],[39,51,52],[40,27,28],[40,35,35],[40,43,48],[40,52,52],[41,32,32],[41,34,36],[41,43,49],[42,32,36],[42,43,49],[43,36,36],[43,43,47],[44,43,43],[44,47,47],[45,47,47],[46,47,47],[47,47,49],[48,45,47]]].freeze,
  }.freeze
  VERIFIED={
    "Data/blue-paldea-opening/Map8007.rxdata"=>"3484d0db2956a9a5bb94d9ff04ce0982e7126f6df0815cad0c545dda34131a4f",
  }.freeze
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end

  def self.patch(mid,raw,role,live=nil)
    row=TABLES[mid]
    return false unless @enabled && row && owned? && PaldeaIntegrated.approved?(mid)
    unless raw.is_a?(RPG::Map) && [raw.width,raw.height]==row.take(2) && raw.events.is_a?(Hash) &&
      role && (role.passages[384]&15)==15 && (role.passages[385]&15)==0 &&
      role.terrain_tags[384]==0 && role.terrain_tags[385]==0 &&
      role.priorities[384]==0 && role.priorities[385]==0
      Paldea02.note("OPEN_GROUND_PORTO_SUL1_8007_REFUSED map=#{mid} geometry_or_role")
      return false
    end
    excluded={}
    raw.events.each_value{|ev| excluded[[ev.x,ev.y]]=true}
    if live
      live.events.each_value{|ev| excluded[[ev.x,ev.y]]=true}
    end
    w,h,spans=row
    table=raw.data
    change=[]
    spans.each do |y,left,right|
      return false unless y>0 && y<h-1 && left>0 && left<=right && right<w-1
      (left..right).each do |x|
        # Preserve NPC occupancy, entrance tiles, overlays and every non-384 tile.
        next if excluded[[x,y]]
        next unless table[x,y,0]==384 && table[x,y,1]==0 && table[x,y,2]==0
        change << [x,y]
      end
    end
    finished=[]
    begin
      change.each do |x,y|
        table[x,y,0]=385
        finished << [x,y]
      end
    rescue StandardError
      finished.reverse_each{|x,y| table[x,y,0]=384}
      raise
    end
    Paldea02.note("OPEN_GROUND_PORTO_SUL1_8007 #{live ? 'CONTINUE' : 'FRESH'} map=#{mid} opened=#{finished.length}") unless finished.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_PORTO_SUL1_8007_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      ret=super
      if PaldeaOpenPortoSul8007QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && PaldeaOpenPortoSul8007QA::TABLES.key?(live.map_id)
          PaldeaOpenPortoSul8007QA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
        end
      end
      ret
    end
  end

  def self.bind!
    return false unless owned?
    crypto=BlueMapIDKalosStartSeal.crypto
    VERIFIED.each{|file,pin| PaldeaAndroidDisposableProfile.verify!(file,pin,crypto,4_000_000)}
    @enabled=true
    EventHandlers.add(:on_game_map_setup,:paldea_open_porto_sul1_8007_qa,
      proc{|id,raw,role| PaldeaOpenPortoSul8007QA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_PORTO_SUL1_8007_READY maps=8007")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_PORTO_SUL1_8007_DISABLED",e)
    false
  end
end
PaldeaOpenPortoSul8007QA.bind!
