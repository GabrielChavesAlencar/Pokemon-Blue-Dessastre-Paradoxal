# frozen_string_literal: true
# Paldea QA: two audited exterior maps, no change to the art or to native water.
module PaldeaFreeWalkLeagueExterior8033QA
  SPEC={
    8033=>[137,40,829,"5ab6f23757dbb6f9aea7e883d6cf39588d98a34fe1c9d1e8565b6e7bf93d2ef3",[
      [15,16,16],[16,14,23],[16,35,41],[16,55,57],[17,13,28],[17,30,41],[17,56,57],[18,12,27],[18,31,41],[18,56,57],
      [19,4,4],[19,7,7],[19,13,16],[19,41,41],[19,56,57],[20,4,7],[20,15,16],[20,41,42],[20,52,52],[20,56,57],
      [21,3,7],[21,16,16],[21,41,42],[21,52,57],[22,1,4],[22,7,8],[22,12,12],[22,15,16],[22,41,42],[22,51,52],
      [22,54,57],[23,3,3],[23,7,7],[23,12,16],[23,41,45],[23,50,51],[23,55,57],[24,3,3],[24,7,7],[24,11,13],
      [24,15,16],[24,41,44],[24,51,51],[24,55,57],[25,3,8],[25,12,12],[25,16,16],[25,41,44],[25,52,57],[26,1,3],
      [26,6,9],[26,12,12],[26,16,27],[26,30,45],[26,52,57],[27,1,3],[27,6,7],[27,12,26],[27,29,44],[27,50,52],
      [27,55,57],[28,1,3],[28,11,25],[28,28,44],[28,49,52],[28,57,57],[29,1,5],[29,10,24],[29,27,46],[29,49,50],
      [29,57,57],[30,1,6],[30,8,24],[30,27,46],[30,50,50],[30,57,57],[31,1,24],[31,27,46],[31,49,50],[31,55,57],
      [32,1,24],[32,27,57],[33,1,24],[33,27,57],[34,1,24],[34,27,57],[35,1,24],[35,28,57],[36,1,26],[36,28,57],
      [37,1,26],[37,28,57],[38,1,26],[38,28,57],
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
    Paldea02.note("PALDEA_LEAGUE_EXTERIOR_8033_FREE_WALK map=#{id} land=#{count} expected=#{spec[2]}") if count>0
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_LEAGUE_EXTERIOR_8033_FREE_WALK_SKIPPED",e)
    false
  end
  module LoadCached
    def load_map(*a,**kw,&blk)
      result=super
      begin
        if $map_factory.is_a?(PokemonMapFactory)
          $map_factory.maps.each do |live|
            next unless live.is_a?(Game_Map) && PaldeaFreeWalkLeagueExterior8033QA::SPEC.key?(live.map_id)
            PaldeaFreeWalkLeagueExterior8033QA.apply(live.map_id,live.instance_variable_get(:@map),live)
          end
        end
      rescue StandardError,ScriptError=>e
        Paldea02.fail_at("PALDEA_LEAGUE_EXTERIOR_8033_FREE_WALK_LOAD_SKIPPED",e)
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
        Paldea02.fail_at("PALDEA_LEAGUE_EXTERIOR_8033_FREE_WALK_BASE_SKIPPED_#{id}",e)
      end
    end
    return false if @verified.empty?
    EventHandlers.add(:on_game_map_setup,:paldea_qa_league_exterior_8033_free_walk,
      proc{|id,map,tileset| PaldeaFreeWalkLeagueExterior8033QA.apply(id,map,tileset)})
    Game.singleton_class.prepend(LoadCached) unless Game.singleton_class.ancestors.include?(LoadCached)
    @bound=true
  end
end
PaldeaFreeWalkLeagueExterior8033QA.bind!
