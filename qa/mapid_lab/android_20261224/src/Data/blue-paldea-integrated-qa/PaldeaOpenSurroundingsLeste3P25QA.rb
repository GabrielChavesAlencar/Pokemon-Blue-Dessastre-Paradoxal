# frozen_string_literal: true
# Reversible data-only terrain experiment. Never activate outside the owned QA clone.
module PaldeaOpenSurroundings8023QA
  TABLES={
    8023=>[139,57,[[1,9,13],[1,17,18],[1,23,55],[1,61,70],[1,72,86],[1,88,91],[2,8,13],[2,17,20],[2,33,50],[2,53,55],[2,61,70],[2,72,73],[2,75,79],[2,81,86],[2,88,91],[3,6,12],[3,17,25],[3,36,52],[3,54,58],[3,60,71],[3,74,91],[4,2,3],[4,5,11],[4,13,13],[4,18,21],[4,24,27],[4,30,35],[4,37,53],[4,56,92],[5,1,8],[5,12,13],[5,19,21],[5,27,27],[5,30,37],[5,40,56],[5,58,68],[5,70,76],[5,78,92],[6,1,5],[6,11,13],[6,17,17],[6,20,21],[6,27,27],[6,30,32],[6,37,38],[6,41,57],[6,61,65],[6,67,67],[6,70,76],[6,79,93],[7,1,3],[7,11,18],[7,21,23],[7,27,27],[7,30,31],[7,37,37],[7,42,44],[7,49,53],[7,62,64],[7,71,72],[7,80,82],[7,84,94],[8,1,3],[8,11,14],[8,16,19],[8,22,23],[8,27,27],[8,30,31],[8,36,40],[8,43,49],[8,51,54],[8,56,57],[8,81,81],[8,84,85],[8,88,95],[9,1,3],[9,7,7],[9,11,13],[9,19,20],[9,23,27],[9,31,31],[9,36,41],[9,44,48],[9,51,64],[9,82,84],[9,88,90],[9,94,97],[10,1,3],[10,5,7],[10,11,13],[10,24,27],[10,35,42],[10,46,48],[10,51,52],[10,82,84],[10,88,88],[10,95,101],[11,1,8],[11,11,13],[11,22,22],[11,25,27],[11,34,44],[11,95,101],[12,1,5],[12,11,16],[12,26,28],[12,33,46],[12,52,55],[12,58,58],[12,60,66],[12,96,97],[12,99,103],[13,1,1],[13,12,18],[13,24,24],[13,27,27],[13,33,37],[13,39,45],[13,49,59],[13,62,64],[13,95,102],[14,1,2],[14,5,5],[14,11,15],[14,18,20],[14,24,25],[14,28,28],[14,33,38],[14,40,50],[14,55,55],[14,58,59],[14,62,65],[14,92,103],[15,1,12],[15,14,14],[15,18,18],[15,21,26],[15,29,29],[15,36,36],[15,40,43],[15,45,47],[15,55,55],[15,57,64],[15,91,92],[15,95,102],[16,1,4],[16,7,11],[16,18,18],[16,22,26],[16,41,47],[16,55,55],[16,58,63],[16,91,92],[16,96,101],[17,1,3],[17,7,8],[17,18,18],[17,22,26],[17,39,47],[17,55,60],[17,62,65],[17,98,101],[18,1,3],[18,7,8],[18,15,26],[18,28,28],[18,39,44],[18,46,48],[18,50,51],[18,53,58],[18,61,63],[18,65,66],[18,99,99],[18,101,101],[19,1,1],[19,3,3],[19,5,8],[19,12,16],[19,18,28],[19,40,55],[19,58,63],[19,66,67],[19,97,99],[20,1,3],[20,5,15],[20,19,30],[20,36,37],[20,39,44],[20,98,99],[21,1,3],[21,7,9],[21,13,13],[21,19,20],[21,25,31],[21,33,34],[21,37,44],[21,56,56],[21,99,100],[22,1,4],[22,8,9],[22,25,31],[22,34,39],[22,41,44],[22,99,100],[23,1,5],[23,9,9],[23,23,28],[23,30,32],[23,34,38],[23,43,43],[23,79,79],[23,98,100],[24,1,3],[24,9,12],[24,26,28],[24,30,32],[24,35,37],[24,78,80],[24,97,100],[25,1,3],[25,10,10],[25,26,33],[25,35,41],[25,79,79],[25,97,99],[26,1,3],[26,7,8],[26,21,21],[26,23,24],[26,27,28],[26,31,33],[26,35,38],[26,40,41],[26,72,72],[26,98,98],[27,1,1],[27,3,9],[27,19,21],[27,24,29],[27,32,33],[27,36,38],[27,78,78],[28,1,3],[28,6,8],[28,15,15],[28,17,18],[28,20,23],[28,26,29],[28,32,32],[28,37,39],[29,1,3],[29,7,7],[29,15,23],[29,26,29],[29,34,34],[29,36,36],[29,38,40],[29,86,86],[30,1,3],[30,7,7],[30,15,16],[30,18,29],[30,34,34],[30,36,36],[30,39,41],[31,1,3],[31,7,7],[31,16,20],[31,23,23],[31,28,29],[31,34,34],[31,36,36],[31,39,41],[31,44,44],[32,1,10],[32,14,15],[32,24,30],[32,33,34],[32,37,37],[32,39,39],[32,41,44],[33,1,8],[33,14,17],[33,20,24],[33,27,28],[33,30,31],[33,34,34],[33,37,37],[33,43,44],[34,1,8],[34,15,18],[34,20,30],[34,34,34],[34,37,37],[34,41,44],[35,1,6],[35,8,8],[35,17,30],[35,32,34],[35,37,38],[35,42,44],[36,1,4],[36,8,8],[36,18,30],[36,32,32],[36,37,38],[36,41,42],[36,44,44],[37,1,6],[37,14,16],[37,27,32],[37,38,41],[37,43,43],[38,14,21],[38,23,24],[38,34,34],[38,38,39],[39,3,21],[39,24,25],[39,27,31],[39,42,44],[39,49,51],[39,55,55],[40,3,8],[40,10,14],[40,16,21],[40,25,25],[40,30,43],[40,48,51],[41,1,19],[41,21,22],[41,29,34],[41,36,36],[41,38,39],[41,41,44],[41,46,53],[42,1,16],[42,18,23],[42,30,34],[42,36,37],[42,40,44],[42,46,47],[43,1,12],[43,21,25],[43,29,30],[43,36,37],[43,42,46],[44,1,15],[44,21,29],[44,42,42],[44,44,45],[45,1,14],[45,18,18],[45,20,22],[45,24,24],[45,44,44],[46,1,14],[46,18,22],[47,1,8],[47,10,11],[47,13,14],[47,18,22],[47,25,26],[48,1,6],[48,9,13],[48,15,15],[48,17,22],[48,26,26],[48,63,63],[49,1,18],[49,20,22],[49,26,30],[49,61,63],[50,1,31],[50,59,64],[51,1,15],[51,17,34],[51,57,63],[52,1,18],[52,20,38],[52,56,66],[52,69,72],[53,1,6],[53,9,15],[53,17,42],[53,55,74],[54,1,5],[54,9,14],[54,16,47],[54,49,62],[54,64,74],[55,1,5],[55,8,74]]].freeze,
  }.freeze
  P25_ROAD=[[[[33,22]],[[33,21],[34,22]],[[32,22],[33,23]]],[[[33,24]],[[32,24],[33,25]],[[33,23],[34,24]]],[[[35,27],[35,28]],[[35,26],[36,27]],[[34,27],[34,28],[35,29],[36,28]]]].freeze
  P25_ROAD.each{|group| group.each{|cells|cells.each(&:freeze).freeze}.freeze}
  VERIFIED={
    "Data/blue-paldea-campaign-android/Map8023.rxdata"=>"2a9100ba2860c106d3d08efb5d119d35ccef9db4f05aafd2af5c7a409f88c5f7",
    "Data/blue-paldea-campaign-android/Role8023.rxdata"=>"943885fb1364c4606b7c92995166baf79f24c7357d170895c25638cba3fb13d3",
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
      Paldea02.note("OPEN_GROUND_SURROUNDINGS_8023_REFUSED map=#{mid} geometry_or_role")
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
      return false unless y>0 && y<h-1 && left>0 && left<=right && right<w-1 && right<104 && (y<23 || y>38 || right<47 || left>68)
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
    atlas_p25(table,excluded)
    Paldea02.note("OPEN_GROUND_SURROUNDINGS_8023 #{live ? 'CONTINUE' : 'FRESH'} map=#{mid} opened=#{finished.length}") unless finished.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_SURROUNDINGS_8023_EXCEPTION",e)
    false
  end

  def self.atlas_p25(table,excluded)
    layers=proc{|x,y| [table[x,y,0],table[x,y,1],table[x,y,2]]}
    P25_ROAD.each do |cells,anchor,rim|
      next if cells.any?{|p|excluded[p]} ||
        !anchor.all?{|x,y| layers.call(x,y)==[385,0,0]} ||
        !rim.all?{|x,y| layers.call(x,y)==[384,0,0]}
      before=cells.map{|x,y| layers.call(x,y)}
      next unless before.all?{|t|t==[384,0,0]}
      writes=[]
      begin
        cells.each do |x,y|
          table[x,y,0]=385
          writes << [x,y]
        end
      rescue StandardError,ScriptError
        writes.reverse_each{|x,y|table[x,y,0]=384}
        raise
      end
      Paldea02.note("PALDEA_ATLAS_LESTE3_P25 map=8023 opened=#{writes.length}")
    end
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      ret=super
      if PaldeaOpenSurroundings8023QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && PaldeaOpenSurroundings8023QA::TABLES.key?(live.map_id)
          PaldeaOpenSurroundings8023QA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_open_surroundings_8023_qa,
      proc{|id,raw,role| PaldeaOpenSurroundings8023QA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_SURROUNDINGS_8023_READY maps=8023")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_SURROUNDINGS_8023_DISABLED",e)
    false
  end
end
PaldeaOpenSurroundings8023QA.bind!
