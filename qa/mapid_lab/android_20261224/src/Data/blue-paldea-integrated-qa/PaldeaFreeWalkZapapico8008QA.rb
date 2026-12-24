# frozen_string_literal: true
# Paldea QA: two audited exterior maps, no change to the art or to native water.
module PaldeaFreeWalkZapapico8008QA
  SPEC={
    8008=>[56,53,1962,"51c7f7ccda470a39f7e3f557f2df84dffeb9ae1a5010713ac3c4fab3f6b8bc00",[
      [1,13,54],[2,1,12],[2,15,49],[2,53,54],[3,1,11],[3,16,49],[3,54,54],[4,1,6],[4,8,11],[4,16,49],
      [4,53,54],[5,1,5],[5,9,11],[5,16,49],[5,53,54],[6,1,5],[6,9,23],[6,27,29],[6,32,54],[7,1,1],
      [7,3,6],[7,8,22],[7,27,30],[7,35,43],[7,48,54],[8,7,23],[8,27,31],[8,39,39],[8,48,54],[9,7,13],
      [9,16,24],[9,26,33],[9,47,54],[10,7,13],[10,17,35],[10,43,54],[11,1,1],[11,3,3],[11,7,13],[11,17,54],
      [12,1,10],[12,12,13],[12,17,54],[13,1,8],[13,13,15],[13,20,54],[14,1,7],[14,13,15],[14,23,54],[15,1,7],
      [15,13,15],[15,20,21],[15,25,54],[16,1,7],[16,11,15],[16,20,54],[17,1,24],[17,31,54],[18,1,15],[18,21,21],
      [18,31,54],[19,1,15],[19,21,21],[19,31,40],[19,47,54],[20,1,3],[20,21,21],[20,33,40],[20,54,54],[21,2,3],
      [21,16,21],[21,33,37],[21,49,51],[22,1,3],[22,16,21],[22,33,37],[22,42,51],[23,1,28],[23,33,37],[23,42,42],
      [23,46,50],[24,1,37],[24,42,42],[24,46,50],[25,1,8],[25,12,30],[25,35,36],[25,46,50],[26,1,8],[26,12,30],
      [26,35,36],[26,46,54],[27,1,8],[27,12,12],[27,15,26],[27,35,36],[27,46,53],[28,1,8],[28,15,26],[28,35,36],
      [28,43,54],[29,1,10],[29,15,26],[29,36,36],[29,43,54],[30,1,10],[30,15,15],[30,19,23],[30,25,26],[30,40,54],
      [31,1,10],[31,15,15],[31,20,22],[31,26,31],[31,38,54],[32,1,11],[32,14,15],[32,21,22],[32,26,31],[32,38,54],
      [33,1,14],[33,21,22],[33,26,31],[33,38,46],[33,48,54],[34,1,14],[34,21,21],[34,25,32],[34,38,44],[34,50,54],
      [35,1,14],[35,25,26],[35,28,43],[35,46,48],[35,53,54],[36,3,4],[36,6,16],[36,25,26],[36,31,41],[36,45,51],
      [37,7,16],[37,20,21],[37,24,28],[37,34,40],[37,43,44],[37,46,53],[38,7,31],[38,34,37],[38,42,43],[38,48,52],
      [39,7,14],[39,17,27],[39,29,43],[39,48,51],[40,1,13],[40,18,26],[40,30,31],[40,33,43],[40,48,51],[41,1,13],
      [41,18,26],[41,30,30],[41,33,51],[42,1,14],[42,18,20],[42,25,27],[42,30,30],[42,34,44],[42,48,51],[43,1,14],
      [43,19,20],[43,25,30],[43,33,43],[43,48,51],[44,1,10],[44,17,20],[44,25,44],[44,48,51],[45,1,1],[45,4,7],
      [45,14,22],[45,24,44],[45,47,54],[46,9,22],[46,24,32],[46,34,54],[47,6,20],[47,25,31],[47,34,54],[48,6,16],
      [48,25,31],[48,35,54],[49,7,15],[49,24,31],[49,34,54],[50,6,15],[50,23,54],[51,6,16],[51,19,54],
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
    Paldea02.note("PALDEA_ZAPAPICO_8008_FREE_WALK map=#{id} land=#{count} expected=#{spec[2]}") if count>0
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ZAPAPICO_8008_FREE_WALK_SKIPPED",e)
    false
  end
  module LoadCached
    def load_map(*a,**kw,&blk)
      result=super
      begin
        if $map_factory.is_a?(PokemonMapFactory)
          $map_factory.maps.each do |live|
            next unless live.is_a?(Game_Map) && PaldeaFreeWalkZapapico8008QA::SPEC.key?(live.map_id)
            PaldeaFreeWalkZapapico8008QA.apply(live.map_id,live.instance_variable_get(:@map),live)
          end
        end
      rescue StandardError,ScriptError=>e
        Paldea02.fail_at("PALDEA_ZAPAPICO_8008_FREE_WALK_LOAD_SKIPPED",e)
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
        Paldea02.fail_at("PALDEA_ZAPAPICO_8008_FREE_WALK_BASE_SKIPPED_#{id}",e)
      end
    end
    return false if @verified.empty?
    EventHandlers.add(:on_game_map_setup,:paldea_qa_zapapico_8008_free_walk,
      proc{|id,map,tileset| PaldeaFreeWalkZapapico8008QA.apply(id,map,tileset)})
    Game.singleton_class.prepend(LoadCached) unless Game.singleton_class.ancestors.include?(LoadCached)
    @bound=true
  end
end
PaldeaFreeWalkZapapico8008QA.bind!
