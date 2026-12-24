# frozen_string_literal: true
# Reversible data-only terrain experiment. Never activate outside the owned QA clone.
module PaldeaOpenCortondoQA
  TABLES={
    8003=>[110,50,[[1,5,67],[2,5,10],[2,13,67],[3,6,9],[3,13,45],[3,48,56],[3,59,60],[3,63,67],[4,6,9],[4,13,17],[4,21,35],[4,39,45],[4,48,56],[4,59,59],[4,66,67],[5,5,17],[5,22,35],[5,40,46],[5,48,56],[5,59,59],[5,67,67],[6,4,6],[6,9,13],[6,22,35],[6,40,46],[6,59,59],[6,67,67],[7,4,6],[7,9,13],[7,22,24],[7,28,31],[7,35,35],[7,40,46],[7,59,61],[8,12,13],[8,22,24],[8,27,31],[8,35,53],[8,59,61],[8,65,65],[9,13,13],[9,22,25],[9,27,31],[9,35,38],[9,59,62],[9,64,65],[10,13,17],[10,22,38],[10,54,65],[11,13,19],[11,21,38],[11,54,64],[12,13,18],[12,22,33],[12,37,38],[12,54,63],[13,13,18],[13,22,32],[13,37,38],[13,54,63],[14,13,17],[14,23,32],[14,37,38],[14,54,63],[15,13,18],[15,22,22],[15,28,32],[15,37,37],[15,44,46],[15,48,57],[15,61,63],[15,67,67],[16,13,22],[16,28,37],[16,44,46],[16,50,57],[16,61,67],[17,13,22],[17,28,32],[17,44,48],[17,50,51],[17,55,56],[17,62,67],[18,13,17],[18,28,32],[18,44,48],[18,50,51],[18,55,57],[18,61,67],[19,1,5],[19,10,17],[19,28,32],[19,46,48],[19,50,52],[19,57,62],[19,66,67],[20,1,5],[20,10,17],[20,23,41],[20,47,48],[20,50,53],[20,57,62],[20,66,67],[21,1,5],[21,10,17],[21,23,36],[21,47,48],[21,50,54],[21,56,63],[21,65,67],[22,1,17],[22,23,30],[22,50,54],[22,56,67],[23,1,30],[23,50,67],[24,1,21],[24,23,24],[24,30,30],[24,50,67],[25,1,24],[26,1,4],[26,8,24],[26,50,54],[26,62,66],[27,1,4],[27,8,24],[27,35,36],[27,42,47],[27,50,52],[27,65,67],[28,1,5],[28,7,24],[28,35,36],[28,42,46],[28,49,52],[28,65,67],[29,1,7],[29,11,29],[29,35,36],[29,42,45],[29,48,50],[29,65,67],[30,1,7],[30,11,30],[30,42,45],[30,47,50],[30,67,67],[31,1,8],[31,21,30],[31,32,32],[31,41,42],[31,47,50],[32,1,9],[32,22,30],[33,1,9],[33,22,30],[33,33,38],[34,1,9],[34,22,30],[34,33,38],[34,54,54],[35,1,5],[35,22,29],[35,33,39],[35,54,54],[35,65,67],[36,1,4],[36,27,29],[36,33,39],[36,54,54],[36,65,67],[37,4,4],[37,24,24],[37,27,29],[37,33,34],[37,54,54],[37,64,67],[38,24,24],[38,27,29],[38,32,34],[38,54,65],[39,22,28],[39,32,34],[39,54,59],[39,63,64],[40,21,27],[40,32,34],[40,54,55],[40,58,59],[40,63,64],[41,21,26],[41,31,32],[41,54,54],[41,64,64],[42,20,24],[42,30,32],[42,43,46],[42,51,54],[42,64,65],[43,21,23],[43,28,32],[43,43,46],[43,51,54],[43,60,67],[44,21,22],[44,27,34],[44,43,46],[44,51,57],[44,60,67],[45,21,21],[45,25,34],[45,43,56],[45,60,67],[46,21,21],[46,25,34],[46,43,56],[46,61,67],[47,24,56],[47,61,67],[48,24,56],[48,61,67]]].freeze,
  }.freeze
  VERIFIED={
    "Data/blue-paldea-opening/Map8003.rxdata"=>"260f5fd084a4bcbc79984ff45af2a466f9cfad198e9b2b4dc4622dc5e4806748",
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
      Paldea02.note("OPEN_GROUND_CORTONDO_REFUSED map=#{mid} geometry_or_role")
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
      return false unless y>0 && y<h-1 && left>0 && left<=right && right<68 && right<w-1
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
    Paldea02.note("OPEN_GROUND_CORTONDO #{live ? 'CONTINUE' : 'FRESH'} map=#{mid} opened=#{finished.length}") unless finished.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_CORTONDO_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      ret=super
      if PaldeaOpenCortondoQA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && PaldeaOpenCortondoQA::TABLES.key?(live.map_id)
          PaldeaOpenCortondoQA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_open_cortondo_qa,
      proc{|id,raw,role| PaldeaOpenCortondoQA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_CORTONDO_READY maps=8003")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_CORTONDO_DISABLED",e)
    false
  end
end
PaldeaOpenCortondoQA.bind!
