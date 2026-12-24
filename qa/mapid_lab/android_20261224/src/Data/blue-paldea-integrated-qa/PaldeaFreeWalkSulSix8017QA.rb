# frozen_string_literal: true
# Paldea QA: two audited exterior maps, no change to the art or to native water.
module PaldeaFreeWalkSulSix8017QA
  SPEC={
    8017=>[62,60,2414,"ddff1bbe67e4cab3c163656774006aa319827705602614bc1a1ba585002befdf",[
      [1,12,60],[2,12,21],[2,23,56],[2,58,60],[3,12,20],[3,24,60],[4,14,20],[4,26,34],[4,36,60],[5,15,22],
      [5,26,28],[5,30,34],[5,36,60],[6,17,23],[6,26,27],[6,31,33],[6,35,60],[7,18,27],[7,31,32],[7,35,60],
      [8,19,32],[8,34,60],[9,19,30],[9,34,35],[9,38,60],[10,19,31],[10,33,35],[10,38,60],[11,16,25],[11,28,31],
      [11,33,35],[11,38,41],[11,44,60],[12,15,25],[12,28,31],[12,33,60],[13,15,25],[13,28,31],[13,33,60],[14,15,31],
      [14,33,60],[15,14,31],[15,33,60],[16,14,30],[16,35,60],[17,14,30],[17,35,60],[18,13,30],[18,35,60],[19,12,30],
      [19,35,57],[19,59,60],[20,11,24],[20,27,30],[20,35,60],[21,8,10],[21,13,23],[21,27,30],[21,35,60],[22,8,11],
      [22,13,24],[22,26,30],[22,35,60],[23,9,11],[23,13,26],[23,29,30],[23,34,60],[24,9,9],[24,13,26],[24,29,30],
      [24,34,60],[25,8,9],[25,13,30],[25,34,60],[26,8,9],[26,13,60],[27,5,9],[27,12,14],[27,17,60],[28,5,7],
      [28,10,14],[28,17,60],[29,6,14],[29,17,23],[29,26,43],[29,46,60],[30,7,23],[30,26,43],[30,46,60],[31,6,16],
      [31,23,23],[31,26,43],[31,46,60],[32,7,15],[32,23,25],[32,28,43],[32,47,60],[33,7,14],[33,19,20],[33,22,25],
      [33,28,60],[34,7,14],[34,17,25],[34,28,53],[34,57,60],[35,7,51],[35,54,57],[35,59,60],[36,8,14],[36,17,58],
      [36,60,60],[37,7,14],[37,23,43],[37,46,58],[37,60,60],[38,7,14],[38,17,17],[38,23,38],[38,40,42],[38,46,54],
      [38,57,59],[39,7,17],[39,23,32],[39,35,35],[39,38,38],[39,41,43],[39,46,54],[39,57,59],[40,7,9],[40,12,23],
      [40,29,32],[40,41,54],[40,57,60],[41,6,12],[41,15,23],[41,29,32],[41,35,35],[41,38,60],[42,6,12],[42,16,17],
      [42,19,23],[42,29,60],[43,6,12],[43,15,16],[43,20,23],[43,29,60],[44,6,16],[44,20,23],[44,29,37],[44,42,53],
      [44,56,60],[45,7,36],[45,43,52],[45,56,60],[46,8,34],[46,42,50],[46,56,60],[47,8,34],[47,37,50],[47,54,60],
      [48,8,34],[48,37,51],[48,53,60],[49,8,60],[50,9,60],[51,11,60],[52,12,48],[52,52,54],[53,13,18],[53,20,45],
      [54,21,25],[54,27,45],[55,23,23],[55,29,44],[56,29,37],[56,40,43],[57,32,33],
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
    Paldea02.note("PALDEA_SUL_SIX_8017_FREE_WALK map=#{id} land=#{count} expected=#{spec[2]}") if count>0
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_SUL_SIX_8017_FREE_WALK_SKIPPED",e)
    false
  end
  module LoadCached
    def load_map(*a,**kw,&blk)
      result=super
      begin
        if $map_factory.is_a?(PokemonMapFactory)
          $map_factory.maps.each do |live|
            next unless live.is_a?(Game_Map) && PaldeaFreeWalkSulSix8017QA::SPEC.key?(live.map_id)
            PaldeaFreeWalkSulSix8017QA.apply(live.map_id,live.instance_variable_get(:@map),live)
          end
        end
      rescue StandardError,ScriptError=>e
        Paldea02.fail_at("PALDEA_SUL_SIX_8017_FREE_WALK_LOAD_SKIPPED",e)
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
        Paldea02.fail_at("PALDEA_SUL_SIX_8017_FREE_WALK_BASE_SKIPPED_#{id}",e)
      end
    end
    return false if @verified.empty?
    EventHandlers.add(:on_game_map_setup,:paldea_qa_sul_six_8017_free_walk,
      proc{|id,map,tileset| PaldeaFreeWalkSulSix8017QA.apply(id,map,tileset)})
    Game.singleton_class.prepend(LoadCached) unless Game.singleton_class.ancestors.include?(LoadCached)
    @bound=true
  end
end
PaldeaFreeWalkSulSix8017QA.bind!
