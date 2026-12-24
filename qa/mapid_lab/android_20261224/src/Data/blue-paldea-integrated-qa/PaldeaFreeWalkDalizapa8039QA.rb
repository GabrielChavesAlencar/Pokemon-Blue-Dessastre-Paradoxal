# frozen_string_literal: true
# Paldea QA: two audited exterior maps, no change to the art or to native water.
module PaldeaFreeWalkDalizapa8039QA
  SPEC={
    8039=>[68,44,2322,"849b43717442164f1d91509dbb837301c2f4eb7a41b16d4702b909e16a88278b",[
      [1,1,54],[1,56,62],[1,64,66],[2,1,66],[3,1,66],[4,1,66],[5,1,66],[6,1,66],[7,1,66],[8,1,66],
      [9,1,66],[10,1,30],[10,38,66],[11,1,28],[11,38,66],[12,1,25],[12,38,51],[12,56,64],[13,1,23],[13,38,50],
      [13,58,62],[14,1,22],[14,29,32],[14,34,34],[14,37,48],[14,56,56],[14,58,61],[15,1,24],[15,26,32],[15,34,34],
      [15,44,47],[15,52,66],[16,1,5],[16,7,14],[16,18,26],[16,29,31],[16,50,66],[17,1,20],[17,23,30],[17,35,35],
      [17,49,55],[17,57,66],[18,1,12],[18,19,30],[18,38,43],[18,47,53],[18,55,59],[18,61,66],[19,1,2],[19,4,7],
      [19,9,12],[19,19,24],[19,26,31],[19,35,35],[19,37,43],[19,46,52],[19,55,56],[19,62,66],[20,1,2],[20,5,6],
      [20,9,12],[20,19,32],[20,35,42],[20,44,52],[20,56,56],[20,62,66],[21,5,5],[21,8,8],[21,11,23],[21,26,29],
      [21,35,52],[21,61,66],[22,8,8],[22,12,12],[22,14,26],[22,29,50],[22,52,52],[22,57,58],[22,64,66],[23,8,8],
      [23,12,20],[23,22,29],[23,32,52],[23,57,58],[23,64,66],[24,1,1],[24,7,9],[24,13,25],[24,31,52],[24,56,58],
      [24,61,61],[24,64,66],[25,1,1],[25,7,9],[25,12,16],[25,19,23],[25,27,33],[25,37,42],[25,45,53],[25,56,57],
      [25,61,62],[25,64,66],[26,1,1],[26,5,19],[26,21,25],[26,27,35],[26,37,53],[26,56,56],[26,60,66],[27,1,1],
      [27,7,8],[27,11,13],[27,16,27],[27,29,32],[27,34,53],[27,56,56],[27,60,66],[28,1,1],[28,7,8],[28,11,18],
      [28,20,40],[28,43,66],[29,1,1],[29,4,4],[29,7,8],[29,11,16],[29,22,38],[29,45,62],[29,65,66],[30,1,1],
      [30,4,6],[30,9,14],[30,21,36],[30,38,38],[30,47,57],[30,59,66],[31,1,1],[31,4,38],[31,45,58],[31,60,66],
      [32,1,5],[32,7,29],[32,31,38],[32,45,51],[32,53,53],[32,56,66],[33,1,11],[33,13,25],[33,27,50],[33,53,54],
      [33,57,66],[34,2,6],[34,9,15],[34,17,22],[34,24,28],[34,30,32],[34,35,45],[34,47,66],[35,1,12],[35,14,18],
      [35,21,34],[35,37,40],[35,42,45],[35,47,48],[35,50,66],[36,1,9],[36,11,14],[36,16,45],[36,48,66],[37,1,39],
      [37,42,46],[37,48,66],[38,1,42],[38,45,46],[38,49,55],[38,58,66],[39,1,27],[39,30,39],[39,42,66],[40,1,66],
      [41,1,66],[42,1,66],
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
    Paldea02.note("PALDEA_DALIZAPA_8039_FREE_WALK map=#{id} land=#{count} expected=#{spec[2]}") if count>0
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_DALIZAPA_8039_FREE_WALK_SKIPPED",e)
    false
  end
  module LoadCached
    def load_map(*a,**kw,&blk)
      result=super
      begin
        if $map_factory.is_a?(PokemonMapFactory)
          $map_factory.maps.each do |live|
            next unless live.is_a?(Game_Map) && PaldeaFreeWalkDalizapa8039QA::SPEC.key?(live.map_id)
            PaldeaFreeWalkDalizapa8039QA.apply(live.map_id,live.instance_variable_get(:@map),live)
          end
        end
      rescue StandardError,ScriptError=>e
        Paldea02.fail_at("PALDEA_DALIZAPA_8039_FREE_WALK_LOAD_SKIPPED",e)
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
        Paldea02.fail_at("PALDEA_DALIZAPA_8039_FREE_WALK_BASE_SKIPPED_#{id}",e)
      end
    end
    return false if @verified.empty?
    EventHandlers.add(:on_game_map_setup,:paldea_qa_dalizapa_8039_free_walk,
      proc{|id,map,tileset| PaldeaFreeWalkDalizapa8039QA.apply(id,map,tileset)})
    Game.singleton_class.prepend(LoadCached) unless Game.singleton_class.ancestors.include?(LoadCached)
    @bound=true
  end
end
PaldeaFreeWalkDalizapa8039QA.bind!
