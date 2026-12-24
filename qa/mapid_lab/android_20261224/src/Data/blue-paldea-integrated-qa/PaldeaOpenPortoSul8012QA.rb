# frozen_string_literal: true
# Reversible data-only terrain experiment. Never activate outside the owned QA clone.
module PaldeaOpenPortoSul8012QA
  TABLES={
    8012=>[81,52,[[11,19,19],[11,26,27],[11,56,70],[12,19,19],[12,26,27],[12,55,71],[13,18,19],[13,27,27],[13,37,39],[13,53,53],[13,56,61],[13,63,72],[14,19,20],[14,27,28],[14,38,42],[14,50,53],[14,57,60],[14,63,74],[15,3,5],[15,7,7],[15,19,20],[15,27,31],[15,33,34],[15,38,42],[15,51,53],[15,57,60],[15,62,75],[16,1,7],[16,19,20],[16,24,27],[16,31,31],[16,34,34],[16,38,42],[16,51,51],[16,53,76],[17,1,7],[17,11,12],[17,16,20],[17,24,24],[17,27,27],[17,32,32],[17,34,42],[17,56,77],[18,1,12],[18,14,21],[18,24,24],[18,31,32],[18,35,45],[18,57,78],[19,1,7],[19,10,11],[19,15,21],[19,28,33],[19,36,39],[19,41,41],[19,44,45],[19,57,79],[20,1,6],[20,10,11],[20,15,21],[20,27,34],[20,36,37],[20,41,41],[20,45,45],[20,54,79],[21,1,4],[21,6,6],[21,10,11],[21,15,24],[21,27,28],[21,37,37],[21,41,41],[21,45,46],[21,55,55],[21,58,79],[22,1,4],[22,10,17],[22,19,20],[22,23,24],[22,28,28],[22,35,35],[22,37,37],[22,41,44],[22,55,55],[22,59,79],[23,1,3],[23,7,11],[23,13,14],[23,16,16],[23,20,20],[23,24,24],[23,35,35],[23,37,43],[23,55,55],[23,59,79],[24,1,3],[24,7,8],[24,10,10],[24,15,16],[24,20,20],[24,24,27],[24,38,43],[24,49,51],[24,56,79],[25,1,10],[25,20,20],[25,23,23],[25,27,28],[25,39,43],[25,47,50],[25,56,59],[25,61,74],[25,77,79],[26,1,7],[26,10,10],[26,17,18],[26,20,20],[26,23,23],[26,27,32],[26,39,47],[26,49,50],[26,57,57],[26,59,68],[26,72,75],[26,77,79],[27,3,7],[27,17,18],[27,20,20],[27,23,23],[27,27,32],[27,39,46],[27,60,68],[27,73,79],[28,1,5],[28,7,7],[28,17,18],[28,23,32],[28,39,46],[28,53,56],[28,60,68],[28,74,79],[29,1,4],[29,6,10],[29,14,14],[29,18,19],[29,22,31],[29,38,42],[29,45,46],[29,53,54],[29,60,60],[29,62,63],[29,66,68],[29,74,79],[30,1,4],[30,6,6],[30,9,9],[30,13,14],[30,17,19],[30,22,29],[30,34,42],[30,46,54],[30,57,59],[30,67,69],[30,73,79],[31,1,6],[31,9,9],[31,13,14],[31,18,20],[31,23,28],[31,32,32],[31,34,34],[31,36,36],[31,38,42],[31,46,48],[31,51,54],[31,58,59],[31,69,79],[32,1,4],[32,9,9],[32,13,22],[32,24,28],[32,37,42],[32,47,48],[32,52,54],[32,58,59],[32,70,73],[32,76,79],[33,1,4],[33,8,11],[33,14,17],[33,19,20],[33,22,22],[33,24,28],[33,31,31],[33,37,38],[33,40,42],[33,48,48],[33,53,58],[33,70,74],[33,76,78],[34,1,4],[34,8,10],[34,14,17],[34,19,20],[34,24,27],[34,30,31],[34,37,37],[34,41,42],[34,48,50],[34,56,57],[34,69,77],[35,1,1],[35,3,4],[35,8,10],[35,14,14],[35,17,20],[35,23,27],[35,29,37],[35,41,42],[35,48,48],[35,57,57],[35,66,77],[36,1,1],[36,4,5],[36,8,11],[36,17,23],[36,25,27],[36,29,31],[36,34,37],[36,46,48],[36,57,60],[36,63,63],[36,66,70],[36,75,79],[37,1,2],[37,4,13],[37,17,18],[37,20,22],[37,26,27],[37,30,30],[37,34,40],[37,44,46],[37,57,60],[37,62,63],[37,68,70],[37,75,79],[38,1,2],[38,5,17],[38,26,27],[38,30,30],[38,34,34],[38,38,40],[38,44,45],[38,54,58],[38,60,62],[38,70,70],[38,75,79],[39,1,3],[39,7,17],[39,26,26],[39,31,34],[39,38,40],[39,44,45],[39,54,54],[39,56,57],[39,61,61],[39,70,78],[40,3,5],[40,10,17],[40,23,24],[40,29,29],[40,31,34],[40,38,40],[40,44,45],[40,57,57],[40,68,78],[41,3,7],[41,9,24],[41,29,29],[41,32,33],[41,39,43],[41,57,57],[41,64,65],[41,68,79],[42,3,24],[42,26,30],[42,33,33],[42,39,40],[42,42,42],[42,57,60],[42,64,65],[42,68,79],[43,1,16],[43,19,20],[43,22,23],[43,29,30],[43,33,33],[43,58,79],[44,2,15],[44,18,19],[44,22,23],[44,30,31],[44,33,33],[44,61,61],[44,63,64],[44,70,78],[45,6,6],[45,8,11],[45,23,23],[45,33,34],[45,69,74],[46,33,33]]].freeze,
  }.freeze
  VERIFIED={
    "Data/blue-paldea-opening/Map8012.rxdata"=>"364b49bb68a227edd382f64ec1904127822e56e3d5d0945d444da9435f5d6673",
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
      Paldea02.note("OPEN_GROUND_PORTO_SUL1_8012_REFUSED map=#{mid} geometry_or_role")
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
      return false unless y>0 && y<h-1 && left>0 && left<=right && right<w-1 && y>10 && (y>14 || right<29 || left>35)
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
    Paldea02.note("OPEN_GROUND_PORTO_SUL1_8012 #{live ? 'CONTINUE' : 'FRESH'} map=#{mid} opened=#{finished.length}") unless finished.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_PORTO_SUL1_8012_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      ret=super
      if PaldeaOpenPortoSul8012QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && PaldeaOpenPortoSul8012QA::TABLES.key?(live.map_id)
          PaldeaOpenPortoSul8012QA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_open_porto_sul1_8012_qa,
      proc{|id,raw,role| PaldeaOpenPortoSul8012QA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_PORTO_SUL1_8012_READY maps=8012")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_PORTO_SUL1_8012_DISABLED",e)
    false
  end
end
PaldeaOpenPortoSul8012QA.bind!
