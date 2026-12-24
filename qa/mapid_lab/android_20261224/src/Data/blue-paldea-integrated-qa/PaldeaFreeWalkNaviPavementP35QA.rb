# frozen_string_literal: true
# Paldea QA: two audited exterior maps, no change to the art or to native water.
module PaldeaFreeWalkNavi8038QA
  SPEC={
    8038=>[67,49,1732,"0ecafd4e652b3015aced36d3aca511b0a060f21e1f49fb9bc0f207c59765b656",[
      [1,1,39],[1,42,65],[2,1,35],[2,38,39],[2,42,43],[2,45,46],[2,48,65],[3,1,4],[3,9,35],[3,49,65],
      [4,10,10],[4,13,34],[4,50,65],[5,10,10],[5,13,34],[5,50,65],[6,9,10],[6,14,34],[6,50,65],[7,10,10],
      [7,14,30],[7,32,34],[7,48,51],[7,62,65],[8,10,11],[8,13,30],[8,49,51],[8,62,65],[9,10,11],[9,16,29],
      [9,50,51],[9,62,65],[10,16,28],[10,50,51],[10,54,54],[10,59,60],[10,63,65],[11,16,27],[11,50,51],[11,54,54],
      [11,57,60],[11,63,65],[12,16,27],[12,57,65],[13,16,28],[13,52,56],[14,17,28],[14,47,47],[14,50,58],[15,7,7],
      [15,17,17],[15,19,28],[15,39,39],[15,45,46],[15,49,65],[16,1,1],[16,3,4],[16,7,8],[16,17,17],[16,24,28],
      [16,37,46],[16,48,65],[17,1,4],[17,7,12],[17,16,19],[17,34,34],[17,36,45],[17,48,65],[18,1,23],[18,34,39],
      [18,47,65],[19,12,28],[19,30,31],[19,33,38],[19,41,43],[19,48,65],[20,17,17],[20,28,34],[20,40,41],[20,51,63],
      [21,29,34],[21,36,38],[21,60,60],[22,31,34],[22,36,36],[23,7,9],[23,33,34],[23,45,46],[24,3,24],[24,32,34],
      [24,43,46],[25,1,26],[25,32,34],[25,40,46],[26,1,28],[26,31,32],[26,36,46],[27,1,32],[27,34,46],[28,1,2],
      [28,4,4],[28,7,27],[28,34,46],[29,1,1],[29,9,26],[29,32,47],[30,1,1],[30,10,24],[30,31,41],[30,43,48],
      [31,1,1],[31,10,22],[31,29,47],[32,1,1],[32,14,21],[32,28,47],[33,1,1],[33,14,19],[33,26,50],[34,1,1],
      [34,14,19],[34,24,50],[35,14,50],[36,13,40],[36,42,42],[36,44,50],[36,63,65],[37,14,51],[37,56,56],[37,62,65],
      [38,14,14],[38,17,42],[38,44,51],[38,56,57],[38,62,65],[39,14,14],[39,17,38],[39,40,53],[39,57,58],[39,62,65],
      [40,17,48],[40,50,53],[40,56,65],[41,16,38],[41,40,65],[42,16,42],[42,45,65],[43,15,65],[44,15,45],[44,47,51],
      [44,53,65],[45,9,9],[45,11,53],[45,55,65],[46,1,3],[46,8,65],[47,1,14],[47,16,65],
    ].freeze].freeze,
  }.freeze
  P35_PAVEMENT=[[52,11],[53,11],[61,11],[62,11]].map(&:freeze).freeze
  P35_NAVI={1=>[56,11,"Paldea: Starfall navi guard [QA]"],
    2=>[55,11,"Paldea: Starfall navi camp_door [QA]"]}.freeze
  P35_NAVI.each_value(&:freeze)
  @verified={}
  def self.clone?
    BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.apply(id,raw,role,live=nil)
    spec=SPEC[id]
    return false unless spec && @verified[id] && clone? && raw.is_a?(RPG::Map) &&
      [raw.width,raw.height]==spec[0,2] && raw.events.is_a?(Hash) &&
      (role.passages[384]&15)==15 && (role.passages[385]&15)==0 && role.terrain_tags[385]==0
    occupied={}
    raw.events.each_value{|event|occupied[[event.x,event.y]]=true}
    count=0
    spec[4].each do |y,first,last|
      (first..last).each do |x|
        next if occupied[[x,y]] || raw.data[x,y,0]!=384 || raw.data[x,y,1]!=0 || raw.data[x,y,2]!=0
        raw.data[x,y,0]=385
        count+=1
      end
    end
    live.events.each_value{|event|occupied[[event.x,event.y]]=true} if live
    layers=proc{|x,y| [raw.data[x,y,0],raw.data[x,y,1],raw.data[x,y,2]]}
    identity=P35_NAVI.all?{|eid,signature| event=raw.events[eid]; event && [event.x,event.y,event.name]==signature}
    states=P35_PAVEMENT.map{|x,y| layers.call(x,y)}
    valid=identity && P35_PAVEMENT.all?{|x,y|
      !occupied[[x,y]] && !occupied[[x,y+1]] && layers.call(x,y+1)==[385,0,0] &&
        layers.call(x,y-1)==[384,0,0]
    }
    if valid && states.all?{|value| value==[384,0,0]}
      written=[]
      begin
        P35_PAVEMENT.each do |x,y|
          raw.data[x,y,0]=385
          written << [x,y]
        end
      rescue StandardError
        written.reverse_each{|x,y| raw.data[x,y,0]=384}
        raise
      end
      Paldea02.note("PALDEA_ATLAS_NAVI_P35_PAVEMENT map=8038 opened=4")
    elsif !(valid && states.all?{|value| value==[385,0,0]})
      Paldea02.note("PALDEA_ATLAS_NAVI_P35_REFUSED map=8038")
    end
    Paldea02.note("PALDEA_NAVI_8038_FREE_WALK map=#{id} land=#{count} expected=#{spec[2]}") if count>0
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_NAVI_8038_FREE_WALK_SKIPPED",e)
    false
  end
  module LoadCached
    def load_map(*a,**kw,&blk)
      result=super
      begin
        if $map_factory.is_a?(PokemonMapFactory)
          $map_factory.maps.each do |live|
            next unless live.is_a?(Game_Map) && PaldeaFreeWalkNavi8038QA::SPEC.key?(live.map_id)
            PaldeaFreeWalkNavi8038QA.apply(live.map_id,live.instance_variable_get(:@map),live,live)
          end
        end
      rescue StandardError,ScriptError=>e
        Paldea02.fail_at("PALDEA_NAVI_8038_FREE_WALK_LOAD_SKIPPED",e)
      end
      result
    end
  end
  def self.bind!
    return false unless clone?
    return true if @bound
    crypto=BlueMapIDKalosStartSeal.crypto
    SPEC.each do |id,spec|
      begin
        PaldeaAndroidDisposableProfile.verify!("Data/blue-paldea-campaign-android/Map#{id}.rxdata",spec[3],crypto,2_000_000)
        @verified[id]=true
      rescue StandardError,ScriptError=>e
        Paldea02.fail_at("PALDEA_NAVI_8038_FREE_WALK_BASE_SKIPPED_#{id}",e)
      end
    end
    return false if @verified.empty?
    EventHandlers.add(:on_game_map_setup,:paldea_qa_navi_8038_free_walk,
      proc{|id,map,tileset| PaldeaFreeWalkNavi8038QA.apply(id,map,tileset)})
    Game.singleton_class.prepend(LoadCached) unless Game.singleton_class.ancestors.include?(LoadCached)
    @bound=true
  end
end
PaldeaFreeWalkNavi8038QA.bind!
