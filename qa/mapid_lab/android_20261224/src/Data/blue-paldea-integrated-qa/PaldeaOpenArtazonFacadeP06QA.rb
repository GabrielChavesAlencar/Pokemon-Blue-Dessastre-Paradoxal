# frozen_string_literal: true
# Reversible data-only terrain experiment. Never activate outside the owned QA clone.
module PaldeaOpenArtazonQA
  TABLES={
    8004=>[104,64,[[1,1,25],[1,29,40],[1,45,51],[1,55,61],[2,1,3],[2,6,25],[2,29,40],[2,45,50],[2,55,61],[3,1,3],[3,7,8],[3,11,24],[3,30,39],[3,45,50],[3,55,61],[4,1,1],[4,7,8],[4,12,25],[4,29,38],[4,46,50],[4,55,61],[5,1,1],[5,5,8],[5,12,18],[5,22,38],[5,47,56],[5,60,61],[6,1,1],[6,5,8],[6,12,17],[6,22,38],[6,47,55],[6,60,61],[7,6,17],[7,22,22],[7,49,55],[7,60,61],[8,1,1],[8,5,16],[8,50,55],[8,60,61],[9,1,16],[9,20,21],[9,24,39],[9,44,46],[9,50,61],[10,1,3],[10,8,16],[10,20,21],[10,24,25],[10,39,39],[10,44,46],[10,50,61],[11,1,3],[11,8,12],[11,16,21],[11,24,36],[11,39,40],[11,44,46],[11,50,61],[12,1,3],[12,8,12],[12,17,21],[12,24,29],[12,39,40],[12,42,45],[12,50,61],[13,1,3],[13,8,12],[13,17,17],[13,21,21],[13,24,25],[13,27,28],[13,38,40],[13,42,43],[13,50,61],[14,1,6],[14,8,12],[14,17,17],[14,21,21],[14,24,25],[14,27,40],[14,42,43],[14,50,53],[14,57,61],[15,1,5],[15,9,16],[15,24,25],[15,27,28],[15,39,40],[15,42,43],[15,47,53],[15,57,61],[16,1,4],[16,9,17],[16,21,21],[16,24,25],[16,39,40],[16,42,53],[16,58,61],[17,1,4],[17,9,11],[17,16,21],[17,24,25],[17,36,40],[17,42,53],[17,58,58],[17,61,61],[18,1,3],[18,9,11],[18,16,21],[18,24,28],[18,30,30],[18,33,33],[18,36,40],[18,42,58],[19,1,3],[19,8,11],[19,16,21],[19,30,30],[19,33,33],[19,36,36],[19,42,57],[20,1,3],[20,8,11],[20,16,22],[20,29,36],[20,42,57],[21,1,3],[21,8,48],[21,51,58],[22,1,14],[22,21,47],[22,51,61],[23,1,4],[23,6,14],[23,21,36],[23,44,47],[23,51,61],[24,1,3],[24,7,14],[24,21,28],[24,34,36],[24,43,48],[24,51,61],[25,1,3],[25,8,8],[25,21,28],[25,34,36],[25,43,45],[25,53,61],[26,1,3],[26,8,8],[26,24,28],[26,34,36],[26,53,61],[27,1,3],[27,7,8],[27,29,36],[27,53,61],[28,28,40],[28,53,61],[29,29,40],[29,53,61],[30,29,40],[30,47,61],[31,1,11],[31,47,61],[32,1,11],[32,47,61],[33,1,11],[33,47,61],[34,1,11],[34,47,61],[35,1,11],[35,47,61],[36,1,2],[36,6,13],[36,47,61],[37,1,2],[37,7,13],[37,39,61],[38,1,2],[38,7,13],[38,39,61],[39,1,2],[39,7,13],[39,16,19],[39,39,61],[40,5,19],[40,39,39],[40,43,61],[41,5,6],[41,9,18],[41,44,61],[42,5,5],[42,10,17],[42,44,55],[42,59,61],[43,5,5],[43,10,17],[43,44,54],[43,59,61],[44,1,5],[44,10,17],[44,32,32],[44,36,36],[44,41,54],[44,59,61],[45,1,5],[45,9,17],[45,32,54],[45,59,61],[46,1,5],[46,9,17],[46,32,61],[47,1,4],[47,9,17],[47,32,61],[48,1,4],[48,9,13],[48,15,20],[48,28,28],[48,32,61],[49,1,12],[49,16,20],[49,23,28],[49,32,39],[49,43,44],[49,47,61],[50,1,11],[50,16,19],[50,23,28],[50,32,39],[50,43,43],[50,48,48],[50,51,61],[51,1,11],[51,16,19],[51,23,28],[51,32,38],[51,43,43],[51,48,48],[51,52,61],[52,1,12],[52,16,28],[52,32,38],[52,48,48],[52,55,61],[53,1,19],[53,22,28],[53,32,39],[53,46,51],[53,55,61],[54,1,18],[54,23,28],[54,32,37],[54,46,51],[54,55,61],[55,1,4],[55,8,18],[55,23,28],[55,32,37],[55,44,61],[56,1,1],[56,8,8],[56,10,18],[56,23,28],[56,32,36],[56,44,61],[57,1,1],[57,11,18],[57,23,28],[57,32,35],[57,41,61],[58,1,1],[58,11,28],[58,32,34],[58,39,61],[59,1,1],[59,11,28],[59,32,34],[59,41,61],[60,1,4],[60,11,28],[60,32,35],[60,41,61],[61,1,4],[61,9,28],[61,32,38],[61,41,61],[62,1,38],[62,41,61]]].freeze,
  }.freeze
  FACADE=[[29,26],[30,26],[29,27]].map(&:freeze).freeze
  UPPER_EDGE=[[30,25],[31,25]].map(&:freeze).freeze
  COURT={2=>[26,38,"Paldea: Artazon Sunflora registration [QA]"],
         13=>[31,39,"Paldea: Exit Brassius's court [QA]"],
         14=>[33,34,"Paldea: Brassius at the Artazon battle court [QA]"]}.freeze
  COURT.each_value(&:freeze)
  VERIFIED={
    "Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8",
    "Data/blue-paldea-opening/Map8004.rxdata"=>"0813cd7cd61418c80f7773e5cc9dadc03854d7c1cfc4b749af507dc0bf16bb45",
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
      Paldea02.note("OPEN_GROUND_ARTAZON_REFUSED map=#{mid} geometry_or_role")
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
      return false unless y>0 && y<h-1 && left>0 && left<=right && right<62 && right<w-1 && (y<31 || y>42 || right<28 || left>38)
      (left..right).each do |x|
        # Preserve NPC occupancy, entrance tiles, overlays and every non-384 tile.
        next if excluded[[x,y]] || FACADE.include?([x,y])
        next unless table[x,y,0]==384 && table[x,y,1]==0 && table[x,y,2]==0
        change << [x,y]
      end
    end
    # The native overlay opens these three facade cells; never close a mixed or
    # foreign preimage. Keep the path to the gym and previous public overlay.
    layers=proc{|x,y| [table[x,y,0],table[x,y,1],table[x,y,2]]}
    frontage=FACADE.map{|x,y| layers.call(x,y)}
    correct_court=COURT.all?{|eid,signature|
      e=raw.events[eid]
      e && [e.x,e.y,e.name]==signature
    }
    landing=[[31,38],[25,38],[33,35]]
    safe=correct_court && UPPER_EDGE.all?{|x,y| layers.call(x,y)==[385,0,0]} &&
      landing.all?{|x,y| layers.call(x,y)==[385,0,0]} &&
      FACADE.none?{|point| excluded[point]} &&
      (!$game_player || !live || $game_map!=live || !FACADE.include?([$game_player.x,$game_player.y]))
    close=safe && frontage.all?{|v| v==[385,0,0]} ? FACADE : []
    Paldea02.note("ARTAZON_FACADE_P06_REFUSED map=8004") unless
      safe && (frontage.all?{|v| v==[385,0,0]} || frontage.all?{|v| v==[384,0,0]})
    finished=[]
    begin
      change.each do |x,y|
        table[x,y,0]=385
        finished << [x,y,384]
      end
      close.each do |x,y|
        table[x,y,0]=384
        finished << [x,y,385]
      end
    rescue StandardError
      finished.reverse_each{|x,y,before| table[x,y,0]=before}
      raise
    end
    Paldea02.note("OPEN_GROUND_ARTAZON #{live ? 'CONTINUE' : 'FRESH'} map=#{mid} opened=#{change.length} facade_closed=#{close.length}") unless finished.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_ARTAZON_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      ret=super
      if PaldeaOpenArtazonQA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && PaldeaOpenArtazonQA::TABLES.key?(live.map_id)
          PaldeaOpenArtazonQA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_open_artazon_qa,
      proc{|id,raw,role| PaldeaOpenArtazonQA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_ARTAZON_READY maps=8004")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_ARTAZON_DISABLED",e)
    false
  end
end
PaldeaOpenArtazonQA.bind!
