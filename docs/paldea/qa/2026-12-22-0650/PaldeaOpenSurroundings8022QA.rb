# frozen_string_literal: true
# Reversible data-only terrain experiment. Never activate outside the owned QA clone.
module PaldeaOpenSurroundings8022QA
  TABLES={
    8022=>[71,51,[[1,40,54],[2,38,54],[3,37,54],[4,39,43],[4,46,54],[5,41,43],[5,47,54],[6,42,44],[6,47,54],[7,42,44],[8,42,44],[9,40,40],[9,42,45],[10,40,40],[10,42,44],[14,42,42],[15,1,2],[16,1,3],[17,1,7],[18,1,4],[18,7,9],[18,37,37],[18,44,44],[19,1,4],[19,8,8],[19,12,15],[19,37,39],[19,42,45],[20,1,4],[20,8,8],[20,12,18],[20,25,25],[20,37,39],[20,41,45],[21,1,3],[21,9,9],[21,12,19],[21,22,25],[21,35,36],[21,38,38],[21,41,45],[22,1,2],[22,9,25],[22,35,38],[22,40,44],[23,1,2],[23,9,24],[23,27,28],[23,37,37],[23,40,42],[24,1,2],[24,9,19],[24,22,24],[24,27,30],[24,32,33],[24,39,39],[25,1,7],[25,9,19],[25,23,24],[25,28,29],[25,33,33],[25,38,39],[26,1,4],[26,10,19],[26,23,24],[26,27,29],[26,32,35],[26,42,43],[27,1,4],[27,10,19],[27,23,29],[27,32,34],[27,41,43],[28,1,4],[28,10,28],[28,31,32],[28,37,41],[29,1,4],[29,7,28],[29,31,31],[29,36,40],[30,2,27],[30,36,37],[30,40,40],[31,1,5],[31,7,14],[31,16,18],[31,21,27],[31,36,36],[31,40,40],[32,1,4],[32,8,13],[32,17,18],[32,22,27],[33,1,4],[33,11,13],[33,17,18],[33,22,23],[33,33,33],[34,1,4],[34,29,29],[34,32,33],[35,1,5],[35,24,25],[35,27,28],[35,31,31],[36,1,4],[36,14,27],[36,30,30],[37,1,4],[37,14,26],[37,29,30],[38,1,4],[38,14,22],[38,25,25],[38,28,33],[39,1,10],[39,13,22],[39,25,25],[39,28,29],[39,31,33],[40,1,6],[40,9,11],[40,14,22],[40,25,25],[40,28,28],[40,32,35],[41,1,6],[41,15,17],[41,20,25],[41,28,28],[41,32,34],[42,1,6],[42,13,13],[42,16,17],[42,21,26],[42,28,28],[42,32,33],[43,1,9],[43,13,14],[43,17,17],[43,23,25],[43,28,28],[43,31,33],[44,1,13],[44,16,17],[44,24,25],[44,28,28],[44,32,32],[45,1,13],[45,20,20],[45,24,24],[45,27,28],[46,1,13],[46,17,18],[46,20,23],[46,27,29],[47,1,21],[48,1,21],[49,1,21]]].freeze,
  }.freeze
  VERIFIED={
    "Data/blue-paldea-campaign-android/Map8022.rxdata"=>"1f6a13dde66b8fa7d004fb8b6248c097dfd55fadb3587a086d0308481b7a30c0",
    "Data/blue-paldea-campaign-android/Role8022.rxdata"=>"59643935a2d6fdf5fc79b47fc34f2f47aef4aa7a016688fdc73202dea809cff5",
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
      Paldea02.note("OPEN_GROUND_SURROUNDINGS_8022_REFUSED map=#{mid} geometry_or_role")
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
    Paldea02.note("OPEN_GROUND_SURROUNDINGS_8022 #{live ? 'CONTINUE' : 'FRESH'} map=#{mid} opened=#{finished.length}") unless finished.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_SURROUNDINGS_8022_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      ret=super
      if PaldeaOpenSurroundings8022QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && PaldeaOpenSurroundings8022QA::TABLES.key?(live.map_id)
          PaldeaOpenSurroundings8022QA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_open_surroundings_8022_qa,
      proc{|id,raw,role| PaldeaOpenSurroundings8022QA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_SURROUNDINGS_8022_READY maps=8022")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_SURROUNDINGS_8022_DISABLED",e)
    false
  end
end
PaldeaOpenSurroundings8022QA.bind!
