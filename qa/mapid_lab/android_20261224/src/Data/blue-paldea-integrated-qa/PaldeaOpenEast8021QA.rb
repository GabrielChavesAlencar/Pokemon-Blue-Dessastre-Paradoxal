# frozen_string_literal: true
# Reversible data-only terrain experiment. Never activate outside the owned QA clone.
module PaldeaOpenEast8021QA
  TABLES={
    8021=>[96,52,[[1,2,11],[1,20,21],[1,28,53],[1,57,64],[2,1,11],[2,20,21],[2,31,51],[2,55,65],[3,1,11],[3,17,21],[3,31,32],[3,35,49],[3,55,66],[4,1,1],[4,4,8],[4,11,16],[4,18,27],[4,31,31],[4,33,35],[4,38,39],[4,53,69],[5,1,3],[5,6,6],[5,8,8],[5,12,15],[5,19,27],[5,33,37],[5,42,43],[5,45,57],[5,60,66],[6,1,3],[6,12,12],[6,19,27],[6,33,34],[6,36,36],[6,39,40],[6,42,49],[6,52,53],[6,56,57],[6,61,64],[7,1,3],[7,12,12],[7,21,27],[7,33,36],[7,39,39],[7,43,44],[7,52,52],[7,56,57],[7,61,63],[8,1,3],[8,11,12],[8,16,17],[8,23,25],[8,27,27],[8,30,36],[8,39,39],[8,43,44],[8,56,56],[8,59,62],[9,1,8],[9,12,13],[9,15,17],[9,24,25],[9,28,29],[9,33,34],[9,36,36],[9,39,39],[9,43,44],[9,52,56],[9,59,60],[9,64,64],[10,1,4],[10,7,8],[10,12,13],[10,16,20],[10,26,26],[10,29,29],[10,33,42],[10,50,56],[10,60,60],[10,62,64],[11,1,4],[11,7,7],[11,10,23],[11,27,27],[11,38,42],[11,50,50],[11,53,56],[11,61,64],[11,68,69],[12,1,1],[12,7,7],[12,10,23],[12,27,28],[12,30,32],[12,38,42],[12,50,50],[12,56,58],[12,60,68],[13,12,23],[13,27,28],[13,31,32],[13,38,42],[13,45,47],[13,56,61],[13,65,68],[14,13,24],[14,28,29],[14,31,35],[14,38,47],[14,51,53],[14,57,61],[14,65,65],[14,67,68],[15,13,24],[15,29,29],[15,31,35],[15,38,53],[15,56,61],[15,68,71],[16,1,3],[16,14,24],[16,31,33],[16,39,51],[16,54,58],[16,61,61],[16,63,64],[16,68,71],[17,2,3],[17,7,11],[17,15,24],[17,29,29],[17,31,32],[17,39,52],[17,54,58],[17,64,64],[17,68,71],[18,1,3],[18,7,7],[18,10,11],[18,15,24],[18,29,29],[18,31,32],[18,39,53],[18,64,73],[19,1,6],[19,10,11],[19,15,24],[19,28,29],[19,31,53],[19,60,60],[19,64,73],[20,4,6],[20,10,16],[20,19,24],[20,29,50],[20,53,53],[20,60,73],[21,5,10],[21,15,16],[21,20,35],[21,38,44],[21,47,49],[21,53,53],[21,60,76],[22,4,5],[22,15,16],[22,20,20],[22,26,26],[22,38,49],[22,53,60],[22,62,73],[23,39,57],[23,59,59],[23,63,72],[24,39,45],[24,48,56],[24,63,72],[25,38,43],[25,45,45],[25,49,50],[25,53,56],[25,63,69],[25,73,77],[26,38,40],[26,43,43],[26,45,45],[26,49,51],[26,53,56],[26,63,69],[26,73,74],[27,39,42],[27,49,57],[27,63,69],[27,73,74],[28,41,42],[28,46,48],[28,51,56],[28,63,64],[28,67,67],[28,72,74],[28,78,79],[29,41,42],[29,46,48],[29,52,56],[29,60,60],[29,63,64],[29,73,74],[29,77,78],[30,40,40],[30,48,48],[30,52,56],[30,60,60],[30,64,64],[30,73,79],[31,39,40],[31,48,53],[31,56,60],[31,64,64],[31,66,66],[31,73,78],[32,36,40],[32,48,53],[32,57,60],[32,66,75],[32,77,78],[33,37,37],[33,48,48],[33,50,53],[33,57,63],[33,67,74],[33,77,77],[34,35,35],[34,49,55],[34,57,57],[34,61,63],[34,67,74],[35,35,36],[35,48,49],[35,51,52],[35,54,54],[35,61,73],[36,35,36],[36,39,47],[36,50,51],[36,61,61],[36,64,66],[36,68,73],[37,35,36],[37,41,41],[37,46,46],[37,58,61],[37,65,65],[37,69,73],[38,35,36],[38,40,42],[38,45,49],[38,55,58],[38,61,61],[38,65,65],[38,69,73],[39,38,49],[39,55,55],[39,58,58],[39,61,64],[39,69,71],[40,37,40],[40,42,42],[40,45,46],[40,48,49],[40,55,55],[40,58,58],[40,61,64],[40,66,70],[41,39,40],[41,42,42],[41,49,51],[41,55,55],[41,58,63],[41,65,68],[42,40,42],[42,51,55],[42,58,58],[43,51,54],[44,51,51]]].freeze,
  }.freeze
  VERIFIED={
    "Data/blue-paldea-campaign-android/Map8021.rxdata"=>"47a3d9f80d635aee61c466f84e3f9616ae86b87d311419af3fac31b6d93398f8",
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
      Paldea02.note("OPEN_GROUND_EAST_8021_REFUSED map=#{mid} geometry_or_role")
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
    Paldea02.note("OPEN_GROUND_EAST_8021 #{live ? 'CONTINUE' : 'FRESH'} map=#{mid} opened=#{finished.length}") unless finished.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_EAST_8021_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      ret=super
      if PaldeaOpenEast8021QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && PaldeaOpenEast8021QA::TABLES.key?(live.map_id)
          PaldeaOpenEast8021QA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_open_east_8021_qa,
      proc{|id,raw,role| PaldeaOpenEast8021QA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_EAST_8021_READY maps=8021")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_EAST_8021_DISABLED",e)
    false
  end
end
PaldeaOpenEast8021QA.bind!
