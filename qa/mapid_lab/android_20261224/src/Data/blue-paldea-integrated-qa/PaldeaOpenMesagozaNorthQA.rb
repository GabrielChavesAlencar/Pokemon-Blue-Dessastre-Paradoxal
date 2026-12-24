# frozen_string_literal: true
# Reversible data-only terrain experiment. Never activate outside the owned QA clone.
module PaldeaOpenMesagozaNorthQA
  TABLES={
    8002=>[100,89,[[1,1,12],[1,16,32],[1,39,98],[2,1,12],[2,16,31],[2,39,98],[3,1,12],[3,17,31],[3,40,65],[3,68,86],[3,89,98],[4,1,12],[4,17,18],[4,22,31],[4,39,40],[4,44,58],[4,62,64],[4,69,77],[4,80,86],[4,90,92],[4,95,98],[5,1,3],[5,8,18],[5,23,31],[5,40,40],[5,45,54],[5,69,76],[5,81,86],[5,90,92],[5,96,98],[6,1,3],[6,8,18],[6,23,35],[6,40,40],[6,46,54],[6,69,76],[6,81,88],[6,91,92],[6,96,98],[7,1,3],[7,8,18],[7,23,30],[7,46,54],[7,67,76],[7,81,87],[7,92,92],[7,96,98],[8,1,3],[8,8,29],[8,67,79],[8,82,87],[8,92,98],[9,1,28],[9,69,79],[9,82,87],[9,92,93],[9,97,98],[10,1,22],[10,25,28],[10,31,31],[10,69,79],[10,83,88],[10,92,92],[10,97,98],[11,1,22],[11,26,27],[11,30,35],[11,70,79],[11,83,92],[11,97,98],[12,1,22],[12,26,26],[12,29,35],[12,71,80],[12,84,92],[12,97,98],[13,1,6],[13,9,22],[13,28,29],[13,32,35],[13,64,64],[13,74,74],[13,77,80],[13,84,92],[13,96,98],[14,1,6],[14,10,19],[14,22,24],[14,27,28],[14,33,35],[14,64,65],[14,68,70],[14,78,80],[14,84,89],[14,96,98],[15,1,6],[15,10,18],[15,23,23],[15,27,28],[15,33,35],[15,64,66],[15,68,70],[15,78,89],[15,97,98],[16,1,6],[16,9,18],[16,27,28],[16,33,35],[16,64,67],[16,69,70],[16,78,88],[16,96,98],[17,1,18],[17,27,28],[17,32,35],[17,64,88],[17,93,98],[18,1,21],[18,27,35],[18,64,87],[18,92,96],[19,1,9],[19,12,21],[19,23,35],[19,64,86],[19,91,95],[20,1,8],[20,13,21],[20,23,35],[20,64,86],[20,91,95],[21,1,8],[21,13,35],[21,64,86],[21,92,95],[22,1,7],[22,13,21],[22,23,35],[22,64,71],[22,73,87],[22,92,92],[22,95,98],[23,1,6],[23,13,35],[23,64,65],[23,69,71],[23,75,88],[23,92,92],[23,95,98],[24,1,6],[24,11,48],[24,51,64],[24,69,72],[24,76,89],[24,92,92],[24,95,98],[25,1,6],[25,11,47],[25,52,64],[25,69,73],[25,78,88],[25,92,92],[25,95,98],[26,2,6],[26,10,47],[26,52,56],[26,60,65],[26,69,72],[26,79,88],[26,92,98],[27,4,17],[27,20,43],[27,56,56],[27,61,72],[27,76,76],[27,81,89],[27,92,98],[28,6,16],[28,20,47],[28,52,72],[28,76,77],[28,82,98],[29,7,16],[29,20,47],[29,52,78],[29,83,98],[30,9,16],[30,20,47],[30,52,76],[30,84,94],[30,98,98],[31,11,34],[31,55,55],[31,66,75],[31,86,94],[31,98,98],[32,12,22],[32,24,34],[32,55,55],[32,66,76],[32,87,91],[33,14,20],[33,24,34],[33,55,55],[33,66,76],[33,88,91],[34,16,19],[34,23,34],[34,55,55],[34,66,77],[34,89,90],[35,17,18],[35,24,34],[35,55,55],[35,66,77],[36,25,27],[36,34,34],[36,70,78],[37,23,27],[37,34,34],[37,55,55],[37,70,79],[38,22,27],[38,34,44],[38,55,64],[38,70,80],[39,21,27],[39,34,44],[39,55,64],[39,70,81],[40,20,27],[40,34,41],[40,57,64],[40,74,81],[41,19,27],[41,34,41],[41,57,64],[41,74,82],[42,18,41],[42,57,67],[42,74,83]]].freeze,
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
    return false unless defined?(PaldeaOpeningTeamStar) && $PokemonGlobal && PaldeaOpeningTeamStar.finished?($PokemonGlobal)
    unless raw.is_a?(RPG::Map) && [raw.width,raw.height]==row.take(2) && raw.events.is_a?(Hash) &&
      role && (role.passages[384]&15)==15 && (role.passages[385]&15)==0 &&
      role.terrain_tags[384]==0 && role.terrain_tags[385]==0 &&
      role.priorities[384]==0 && role.priorities[385]==0
      Paldea02.note("OPEN_GROUND_MESAGOZA_NORTH_REFUSED map=#{mid} geometry_or_role")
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
      return false unless y>0 && y<=42 && left>0 && left<=right && right<w-1 && (y<40 || right<42 || left>56)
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
    Paldea02.note("OPEN_GROUND_MESAGOZA_NORTH #{live ? 'CONTINUE' : 'FRESH'} map=#{mid} opened=#{finished.length}") unless finished.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_MESAGOZA_NORTH_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      ret=super
      if PaldeaOpenMesagozaNorthQA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && PaldeaOpenMesagozaNorthQA::TABLES.key?(live.map_id)
          PaldeaOpenMesagozaNorthQA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_open_mesagoza_north_qa,
      proc{|id,raw,role| PaldeaOpenMesagozaNorthQA.patch(id,raw,role)})
    EventHandlers.add(:on_enter_map,:paldea_open_mesagoza_north_enter,proc do |_prior|
      current=$game_map
      if current.is_a?(Game_Map) && current.map_id==8002
        PaldeaOpenMesagozaNorthQA.patch(8002,current.instance_variable_get(:@map),current,current)
      end
    end)
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_MESAGOZA_NORTH_READY maps=8002")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_MESAGOZA_NORTH_DISABLED",e)
    false
  end
end
PaldeaOpenMesagozaNorthQA.bind!
