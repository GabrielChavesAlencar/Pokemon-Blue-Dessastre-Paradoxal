# frozen_string_literal: true
# Reversible data-only terrain experiment. Never activate outside the owned QA clone.
module PaldeaOpenMesagozaQA
  TABLES={
    8002=>[100,89,[[43,17,20],[43,27,41],[43,57,67],[43,74,83],[44,16,20],[44,27,41],[44,57,67],[44,74,83],[45,16,20],[45,27,41],[45,57,58],[45,77,83],[45,90,98],[46,16,20],[46,60,75],[46,90,97],[47,16,20],[47,28,41],[47,57,83],[48,13,20],[48,28,41],[48,58,87],[49,26,41],[49,43,43],[49,54,54],[49,56,56],[49,58,88],[50,2,24],[50,30,40],[50,42,43],[50,54,54],[50,56,57],[50,59,71],[50,77,88],[51,1,24],[51,30,40],[51,42,43],[51,54,54],[51,56,57],[51,59,71],[51,77,89],[52,12,24],[52,30,40],[52,42,43],[52,54,54],[52,56,57],[52,65,71],[52,77,88],[53,13,24],[53,30,31],[53,37,40],[53,42,43],[53,54,54],[53,56,57],[53,65,70],[53,77,87],[54,14,24],[54,30,31],[54,37,40],[54,42,43],[54,54,54],[54,56,57],[54,65,70],[54,77,86],[55,15,24],[55,30,31],[55,37,41],[55,43,43],[55,54,54],[55,56,56],[55,65,70],[55,77,86],[56,16,31],[56,37,41],[56,43,43],[56,45,45],[56,54,54],[56,56,56],[56,65,70],[56,77,85],[57,16,25],[57,32,42],[57,66,70],[57,77,84],[58,17,25],[58,32,33],[58,40,43],[58,66,70],[58,77,83],[59,18,25],[59,32,33],[59,40,45],[59,66,83],[60,19,25],[60,32,33],[60,40,48],[60,52,53],[60,66,81],[61,20,25],[61,32,33],[61,40,47],[61,52,53],[61,66,80],[62,21,33],[62,44,47],[62,52,53],[62,66,79],[63,23,33],[63,44,47],[63,52,53],[63,60,78],[64,26,38],[64,44,48],[64,51,53],[64,60,76],[65,28,38],[65,44,48],[65,51,75],[66,30,48],[66,51,63],[67,34,47],[67,52,61],[68,42,47],[68,52,60],[69,43,47],[69,52,56],[70,43,48],[70,51,56],[71,43,48],[71,51,56],[72,43,48],[72,51,56],[73,43,48],[73,51,56],[74,45,48],[74,51,53],[75,46,48],[75,51,52],[76,46,48],[76,51,52],[77,48,48],[77,51,51],[83,51,53],[84,51,54],[85,48,48],[85,51,54],[86,47,48],[86,51,54],[87,45,48],[87,51,54]]].freeze,
  }.freeze
  VERIFIED={
    "Data/blue-paldea-opening/Map8002.rxdata"=>"cf67d884af2f1102ccc9aae296289b20d093a219c243b64c3b28613560bf6f10",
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
      Paldea02.note("OPEN_GROUND_MESAGOZA_REFUSED map=#{mid} geometry_or_role")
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
      return false unless y>42 && y<h-1 && left>0 && left<=right && right<w-1 && (y>48 || right<42 || left>56)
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
    Paldea02.note("OPEN_GROUND_MESAGOZA #{live ? 'CONTINUE' : 'FRESH'} map=#{mid} opened=#{finished.length}") unless finished.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_MESAGOZA_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      ret=super
      if PaldeaOpenMesagozaQA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && PaldeaOpenMesagozaQA::TABLES.key?(live.map_id)
          PaldeaOpenMesagozaQA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_open_mesagoza_qa,
      proc{|id,raw,role| PaldeaOpenMesagozaQA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_MESAGOZA_READY maps=8002")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_MESAGOZA_DISABLED",e)
    false
  end
end
PaldeaOpenMesagozaQA.bind!
