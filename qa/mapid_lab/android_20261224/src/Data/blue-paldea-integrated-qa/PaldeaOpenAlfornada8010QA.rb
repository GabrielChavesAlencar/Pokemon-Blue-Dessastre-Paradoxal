# frozen_string_literal: true
# Reversible data-only terrain experiment. Never activate outside the owned QA clone.
module PaldeaOpenAlfornada8010QA
  TABLES={
    8010=>[113,56,[[1,1,48],[1,51,70],[2,1,30],[2,34,47],[2,52,70],[3,1,24],[3,28,29],[3,34,43],[3,47,47],[3,52,70],[4,1,24],[4,28,29],[4,34,43],[4,47,47],[4,52,70],[5,1,23],[5,29,29],[5,34,44],[5,46,48],[5,52,66],[5,68,70],[6,1,4],[6,8,19],[6,21,23],[6,29,44],[6,46,65],[6,69,70],[7,1,4],[7,8,8],[7,11,18],[7,22,36],[7,40,62],[7,64,65],[7,69,70],[8,1,3],[8,11,18],[8,22,36],[8,40,56],[8,59,61],[8,65,65],[8,69,70],[9,1,3],[9,11,18],[9,22,28],[9,30,37],[9,39,55],[9,59,61],[9,64,70],[10,1,28],[10,30,31],[10,33,55],[10,59,62],[10,64,64],[10,66,70],[11,1,11],[11,16,19],[11,22,28],[11,30,31],[11,33,60],[11,63,63],[11,67,70],[12,1,11],[12,16,19],[12,22,28],[12,30,31],[12,33,33],[12,38,60],[12,63,63],[12,67,70],[13,1,11],[13,16,17],[13,22,28],[13,42,60],[13,63,64],[13,66,70],[14,1,11],[14,16,17],[14,22,28],[14,42,51],[14,53,70],[15,1,18],[15,20,24],[15,42,50],[15,54,70],[16,1,14],[16,16,18],[16,20,24],[16,42,50],[16,54,70],[17,1,13],[17,17,24],[17,42,49],[17,55,61],[17,63,70],[18,1,2],[18,6,14],[18,17,24],[18,47,50],[18,54,60],[18,64,70],[19,1,2],[19,9,12],[19,16,24],[19,47,60],[19,63,70],[20,1,3],[20,9,11],[20,15,18],[20,48,61],[20,63,70],[21,1,1],[21,9,11],[21,16,18],[21,47,62],[21,66,70],[22,1,1],[22,9,11],[22,16,18],[22,47,63],[22,66,70],[23,5,12],[23,15,18],[23,48,63],[23,66,70],[24,5,18],[24,51,70],[25,21,21],[25,23,27],[25,31,39],[25,51,70],[26,35,39],[26,51,70],[27,3,22],[27,30,30],[27,35,39],[27,51,51],[27,53,70],[28,1,22],[28,30,33],[28,51,51],[28,53,70],[29,1,22],[29,36,38],[29,51,55],[29,57,70],[30,1,22],[30,36,37],[30,51,70],[31,1,26],[31,51,51],[31,53,61],[31,63,70],[32,1,8],[32,12,26],[32,51,54],[32,56,70],[33,1,1],[33,5,8],[33,13,26],[33,55,57],[33,60,66],[33,68,70],[34,1,1],[34,5,8],[34,13,15],[34,18,29],[34,46,56],[34,58,61],[34,63,68],[34,70,70],[35,1,2],[35,4,8],[35,12,15],[35,19,34],[35,46,55],[35,57,63],[35,65,70],[36,1,15],[36,19,34],[36,41,70],[37,1,15],[37,19,26],[37,29,32],[37,34,40],[37,42,68],[37,70,70],[38,1,26],[38,30,36],[38,38,38],[38,42,70],[39,1,7],[39,10,26],[39,30,39],[39,42,70],[40,1,6],[40,11,37],[40,39,39],[40,42,44],[40,47,70],[41,1,6],[41,11,44],[41,48,70],[42,1,6],[42,11,35],[42,37,43],[42,48,70],[43,1,21],[43,25,39],[43,41,43],[43,48,70],[44,1,11],[44,14,21],[44,26,44],[44,48,70],[45,1,6],[45,10,10],[45,14,21],[45,26,28],[45,31,47],[45,51,70],[46,1,5],[46,10,11],[46,14,21],[46,26,27],[46,31,41],[46,43,47],[46,51,52],[46,56,70],[47,1,5],[47,13,22],[47,25,27],[47,34,41],[47,43,47],[47,51,52],[47,56,70],[48,1,5],[48,13,13],[48,17,23],[48,25,31],[48,34,39],[48,42,51],[48,57,70],[49,1,10],[49,12,14],[49,17,31],[49,34,51],[49,57,59],[49,62,70],[50,1,10],[50,12,14],[50,17,58],[50,63,70],[51,1,58],[51,63,70],[52,1,58],[52,63,70],[53,1,70],[54,1,70]]].freeze,
  }.freeze
  VERIFIED={
    "Data/blue-paldea-campaign-android/Map8010.rxdata"=>"e108d9ca90050cbba4bacf3b1289db8c49cc25994c30cb0a00f5555ff5ac8cef",
    "Data/blue-paldea-campaign-android/Role8010.rxdata"=>"b6995123a2a6945500cdadf4733bc335cc28f5c55b233ba098ab26609c66bf97",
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
      Paldea02.note("OPEN_GROUND_ALFORNADA_8010_REFUSED map=#{mid} geometry_or_role")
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
      return false unless y>0 && y<h-1 && left>0 && left<=right && right<71 && right<w-1 && (y<24 || y>33 || right<40 || left>50)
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
    Paldea02.note("OPEN_GROUND_ALFORNADA_8010 #{live ? 'CONTINUE' : 'FRESH'} map=#{mid} opened=#{finished.length}") unless finished.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_ALFORNADA_8010_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      ret=super
      if PaldeaOpenAlfornada8010QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && PaldeaOpenAlfornada8010QA::TABLES.key?(live.map_id)
          PaldeaOpenAlfornada8010QA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_open_alfornada_8010_qa,
      proc{|id,raw,role| PaldeaOpenAlfornada8010QA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_ALFORNADA_8010_READY maps=8010")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_ALFORNADA_8010_DISABLED",e)
    false
  end
end
PaldeaOpenAlfornada8010QA.bind!
