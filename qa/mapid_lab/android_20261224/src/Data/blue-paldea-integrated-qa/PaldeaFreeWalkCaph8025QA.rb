# frozen_string_literal: true
# Paldea QA: two audited exterior maps, no change to the art or to native water.
module PaldeaFreeWalkCaph8025QA
  SPEC={
    8025=>[72,49,2323,"7c5f011361e1a6d1b0c2d1d6fec28e710110d6ab3285677c29acd08395e3ab1b",[
      [1,1,41],[2,1,41],[3,1,21],[3,24,41],[4,1,21],[4,25,31],[4,37,41],[5,1,21],[5,24,31],[5,37,42],
      [6,1,31],[6,37,42],[7,1,31],[7,33,33],[7,35,42],[8,1,7],[8,10,43],[9,1,35],[9,38,44],[10,1,36],
      [10,39,45],[11,1,37],[11,41,46],[12,1,39],[12,45,47],[13,1,42],[13,49,51],[14,1,46],[14,53,54],[14,56,56],
      [14,62,62],[15,1,6],[15,9,29],[15,33,42],[15,46,50],[15,56,56],[15,62,62],[16,1,6],[16,9,9],[16,12,29],
      [16,33,42],[16,46,54],[16,56,56],[16,62,62],[17,1,6],[17,9,9],[17,13,29],[17,34,43],[17,45,50],[17,53,54],
      [17,56,62],[18,1,9],[18,12,30],[18,34,50],[18,54,54],[18,56,58],[18,60,61],[19,1,3],[19,6,30],[19,34,38],
      [19,41,50],[19,53,54],[19,60,60],[20,1,3],[20,6,24],[20,27,38],[20,42,43],[20,46,52],[20,54,59],[21,1,3],
      [21,6,11],[21,14,39],[21,41,42],[21,45,51],[21,55,57],[22,1,11],[22,15,51],[22,55,57],[23,1,3],[23,5,11],
      [23,14,56],[24,1,2],[24,6,33],[24,35,56],[25,1,2],[25,6,32],[25,36,40],[25,44,51],[25,55,55],[26,1,21],
      [26,23,32],[26,36,40],[26,44,49],[26,55,55],[27,1,21],[27,24,41],[27,43,44],[27,48,49],[27,52,52],[27,54,55],
      [28,1,15],[28,18,18],[28,20,20],[28,24,44],[28,48,49],[28,52,56],[29,1,15],[29,22,22],[29,25,41],[29,44,45],
      [29,47,54],[30,1,17],[30,21,22],[30,25,25],[30,27,40],[30,44,48],[30,52,53],[31,1,24],[31,30,41],[31,44,48],
      [31,52,54],[31,57,57],[32,1,24],[32,30,49],[32,51,57],[33,1,57],[34,1,58],[35,1,60],[36,1,5],[36,7,60],
      [37,1,6],[37,8,58],[37,61,62],[38,1,7],[38,9,19],[38,30,58],[38,61,66],[39,1,9],[39,12,15],[39,18,18],
      [39,25,28],[39,31,35],[39,38,58],[39,61,67],[40,1,11],[40,16,34],[40,39,68],[41,1,36],[41,41,63],[41,66,70],
      [42,1,38],[42,42,60],[42,63,63],[42,66,70],[43,1,40],[43,48,51],[43,55,59],[43,63,63],[43,66,70],[44,1,60],
      [44,63,68],[45,1,67],[46,1,67],[47,1,67],
    ].freeze].freeze,
  }.freeze
  @verified={}
  def self.clone?
    BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.apply(id,raw,role)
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
    Paldea02.note("PALDEA_CAPH_8025_FREE_WALK map=#{id} land=#{count} expected=#{spec[2]}") if count>0
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_CAPH_8025_FREE_WALK_SKIPPED",e)
    false
  end
  module LoadCached
    def load_map(*a,**kw,&blk)
      result=super
      begin
        if $map_factory.is_a?(PokemonMapFactory)
          $map_factory.maps.each do |live|
            next unless live.is_a?(Game_Map) && PaldeaFreeWalkCaph8025QA::SPEC.key?(live.map_id)
            PaldeaFreeWalkCaph8025QA.apply(live.map_id,live.instance_variable_get(:@map),live)
          end
        end
      rescue StandardError,ScriptError=>e
        Paldea02.fail_at("PALDEA_CAPH_8025_FREE_WALK_LOAD_SKIPPED",e)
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
        Paldea02.fail_at("PALDEA_CAPH_8025_FREE_WALK_BASE_SKIPPED_#{id}",e)
      end
    end
    return false if @verified.empty?
    EventHandlers.add(:on_game_map_setup,:paldea_qa_caph_8025_free_walk,
      proc{|id,map,tileset| PaldeaFreeWalkCaph8025QA.apply(id,map,tileset)})
    Game.singleton_class.prepend(LoadCached) unless Game.singleton_class.ancestors.include?(LoadCached)
    @bound=true
  end
end
PaldeaFreeWalkCaph8025QA.bind!
